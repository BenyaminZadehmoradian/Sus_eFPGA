// Block ② of report §7.3: AXI4 (accelerator side, after the clock converter) -> ACE5-Lite (DSU-110 ACP side).
// No AMD IP does this conversion, so it is our own RTL. It only adds the ACE5-Lite request attributes of M8;
// every other signal passes through unchanged. Purely combinational: 0 cycles by construction (design choice;
// an implementation that registers the outputs would add one cycle per channel).
//   AR: ARSNOOP 0b0000 + ARDOMAIN 0b01 (Shareable)        = ReadOnce        (S7 Issue L, Table A7.4)
//   AW: AWSNOOP 0b0001 + AWDOMAIN 0b01 for a cache line sized Regular write = WriteUniqueFull, otherwise
//       AWSNOOP 0b0000 + AWDOMAIN 0b01                    = WriteUniquePtl  (S7 Issue L, Table A7.3, A3.1.8)
//   AxCACHE 0b1111 = Write-Back Read and Write-Allocate   (S7 Issue L, Table A4.4)
// AWSNOOP is 4 bits wide (S7 Issue L: AWSNOOP_WIDTH default 4).
// Full write strobes: WriteUniqueFull also requires "For write transactions all write strobes must be asserted"
// (S7 A8.5.1; S3 Table 10-6: "If AWSNOOP is WriteUniqueFull, then all bytes must be valid"). The code is chosen at
// the AW handshake, before any W beat is seen, so this rests on the manager: the HLS ports are full-width
// ap_uint<256> words written as whole 64-byte lines (H3). axi_mem_model.v counts any violation in err_ace, and
// test/tb_adapter_unit.v (+PARTIAL=1) shows what happens otherwise.
// AxPROT (2026-10-21, assumption M40): the HLS m_axi drives AxPROT = C_M_AXI_*_PROT_VALUE = 0 (Vitis 2025.2.1 RTL),
// i.e. AxPROT[1] = 0 = Secure. S7 Table A4.7: AxPROT[1] 0b0 = Secure, 0b1 = Non-secure physical address space, and
// A4.5.3: "Requests with the same address but to different physical address spaces can decode to different memory
// locations." The program that owns the buffers runs Non-secure (an ordinary OS process), so its cached lines are
// Non-secure; a Secure ACP request to the same address would not be coherent with them. With NONSECURE = 1
// (default) the adapter sets AxPROT[1] = 1; AxPROT[0] (privileged) and AxPROT[2] (instruction) pass through.
// No timing effect (the memory model and the outside-FPGA model do not depend on AxPROT).
// Stash mode (stash_en = 1, study "stash", report §18, assumption M33): the write is a stash into the L2 of core
// stash_lpid: AWSNOOP 0b1001 WriteUniqueFullStash for a cache line sized Regular write, 0b1000 WriteUniquePtlStash
// otherwise (S7 Issue L, Table A7.3 / A8.15), with AWSTASHLPIDEN = 1 and AWSTASHLPID = stash_lpid (S7 A8.7.4;
// S3 §10.3: "Stash requests can target the L2 cache of a selected core by asserting signal AWSTASHLPIDENS and
// indicating the selected core instance number on AWSTASHLPIDS[3:0]"). Not in stash mode both are 0 (S7 A8.7.4:
// "For non-stash transactions, AWSTASHLPIDEN and AWSTASHNIDEN must be LOW").
// ID remap (id_remap = 1, study "mode_b", report §7.3.5, assumption M34): the HLS m_axi sends every transaction on
// ID 0 (report §3.2), and S3 §10.4: "The ACP master must avoid sending more than one outstanding transaction on the
// same AXI ID to prevent the second transaction stalling the interface until the first has completed." With
// id_remap every AR / AW gets its own ACP ID from a pool of NID per direction (round robin; a request waits only if
// the next pool ID is still outstanding); R / B carry the original ID back. The datapath stays combinational (no
// added cycle, M29); the ID table is written at the handshake. Responses must come back in issue order (the
// subordinate side of this adapter keeps AXI's same-ID ordering only then); err_order counts any response that does
// not (the ACP memory model answers in issue order, M34). id_remap = 0: IDs pass through unchanged (zero-extended).
//
// Audit against the official documents (owner 2026-10-20, report §7.3.6; S3 TRM r4p0 + S7 Issue L):
//  * Reorder buffer (reorder = 1, study "mode_b_ooo", assumption M38). S7 A5.3: "The ordering model does not give any
//    ordering guarantees between: ... Transactions with different IDs", but "Transaction responses with the same ID
//    are returned in the same order as the requests were issued" -- the HLS side sees one ID, so when the ACP
//    answers the remapped IDs out of order the adapter must put them back in issue order. reorder = 1: every ACP
//    response is accepted into a per-ID buffer (R: all beats of the transaction, B: the response) and handed to the
//    subordinate in the order the requests were issued (rfifo / wfifo). This path is registered: a response reaches
//    the subordinate one adapter clock after its last beat was accepted from the ACP. The pool ID is busy until the
//    buffered response has been delivered. n_ooo_r / n_ooo_w count the responses that arrived out of issue order.
//    reorder = 0 (default): the combinational pass-through above, unchanged.
//  * AWAKEUP (S3 Table 10-1 "Low_Power_Signals Yes"; S7 A14.1: "The wake-up signals must be asserted to guarantee that
//    a transaction can be accepted", "generated directly from a register" = glitch-free). m_awakeup is a register:
//    set when a request or write data is pending or a transaction is outstanding, cleared when nothing is pending or
//    outstanding (S7 A14.1: "It is recommended, but not required that a wake-up signal is deasserted when no further
//    transactions are required"). Rule kept: once high with AxVALID pending it stays high until the handshake
//    (A14.1.1). Being generated from AxVALID it cannot precede AxVALID (A14.1.1 recommends one cycle before); the
//    ACP memory model with wait_wakeup = 1 (study "wakeup", M36) therefore delays the first acceptance by one cycle,
//    "A Subordinate is permitted to wait for AWAKEUP to be asserted before asserting ARREADY, AWREADY, or WREADY".
//  * Coherency Connection / DVM (S3 §10.5: "If your ACP master does not support DVMs, then tie the SYSCOREQS signal
//    LOW"; S7 A15.6.1 handshake): m_syscoreq = 0 always, so the ACP never sends DVM messages on the AC channel and
//    the AC / CR channels stay idle (m_acready = 0, m_crvalid = 0); n_dvm counts any ACVALID seen (must be 0).
//    S3 §10.5 also: "When SYSCOREQS signal is HIGH, it prevents powering down of the cluster."
//  * Tie-offs of the other ACE5-LiteDVM request signals the ACP has (S3 §10.3: "All ACE5-LiteDVM signals are present
//    on the ACP interface, except AxLOCK and AxQOS"; widths S7 Table B1.x / A6.8 / A8.14 / A10.3 / A12.9), M37:
//    AWATOP 0 (not an atomic, S7 A6: AWATOP 0x00 "Non-atomic"), AxPBHA 0 (S7 A10.2: "their use is IMPLEMENTATION
//    DEFINED"), AxTAGOP 0b00 Invalid / WTAG 0 / WTAGUPDATE 0 (S7 Table A12.9 defaults; S3: memory tagging "only to a
//    basic level"), AWSTASHNID 0 + AWSTASHNIDEN 0 (S7 A8.7.4). RTAG is ignored. The exact ACP signal list is in the
//    DSU-110 Configuration and Integration Manual (not public, S3 §3.4.1 refers to it).
module ace5lite_adapter #(
  parameter IDW = 2,              // subordinate (accelerator) side ID width
  parameter MIDW = 5,             // ACP side ID width (>= log2(NID))
  parameter NID = 32,             // ACP IDs per direction used by id_remap
  parameter AW = 64,
  parameter DW = 256,
  parameter LINE_BYTES = 64,
  parameter MAXBEATS = 2,         // beats per transaction the reorder buffer holds (ACP: AxLEN <= 1, S3 §10.3)
  parameter NONSECURE = 1         // AxPROT[1] = 1 (Non-secure) on the ACP side (M40), else pass-through
)(
  input             clk, input rstn, input id_remap, input reorder,
  input             stash_en,  input [4:0] stash_lpid,
  // AXI4 subordinate side
  input  [IDW-1:0]  s_awid,   input [AW-1:0] s_awaddr, input [7:0] s_awlen, input [2:0] s_awsize,
  input  [1:0]      s_awburst, input [0:0] s_awlock, input [3:0] s_awcache, input [2:0] s_awprot,
  input  [3:0]      s_awqos,  input s_awvalid, output s_awready,
  input  [DW-1:0]   s_wdata,  input [DW/8-1:0] s_wstrb, input s_wlast, input s_wvalid, output s_wready,
  output [IDW-1:0]  s_bid,    output [1:0] s_bresp, output s_bvalid, input s_bready,
  input  [IDW-1:0]  s_arid,   input [AW-1:0] s_araddr, input [7:0] s_arlen, input [2:0] s_arsize,
  input  [1:0]      s_arburst, input [0:0] s_arlock, input [3:0] s_arcache, input [2:0] s_arprot,
  input  [3:0]      s_arqos,  input s_arvalid, output s_arready,
  output [IDW-1:0]  s_rid,    output [DW-1:0] s_rdata, output [1:0] s_rresp, output s_rlast, output s_rvalid,
  input             s_rready,
  // ACE5-Lite manager side
  output [MIDW-1:0] m_awid,   output [AW-1:0] m_awaddr, output [7:0] m_awlen, output [2:0] m_awsize,
  output [1:0]      m_awburst, output [0:0] m_awlock, output [3:0] m_awcache, output [2:0] m_awprot,
  output [3:0]      m_awqos,  output [3:0] m_awsnoop, output [1:0] m_awdomain, output m_awvalid, input m_awready,
  output            m_awstashlpiden, output [4:0] m_awstashlpid,
  output [DW-1:0]   m_wdata,  output [DW/8-1:0] m_wstrb, output m_wlast, output m_wvalid, input m_wready,
  input  [MIDW-1:0] m_bid,    input [1:0] m_bresp, input m_bvalid, output m_bready,
  output [MIDW-1:0] m_arid,   output [AW-1:0] m_araddr, output [7:0] m_arlen, output [2:0] m_arsize,
  output [1:0]      m_arburst, output [0:0] m_arlock, output [3:0] m_arcache, output [2:0] m_arprot,
  output [3:0]      m_arqos,  output [3:0] m_arsnoop, output [1:0] m_ardomain, output m_arvalid, input m_arready,
  input  [MIDW-1:0] m_rid,    input [DW-1:0] m_rdata, input [1:0] m_rresp, input m_rlast, input m_rvalid,
  output m_rready,
  // ---- added 2026-10-20 (audit, report §7.3.6): wake-up, Coherency Connection + DVM channels, tie-offs
  output            m_awakeup,                         // S7 A14.1 (Low_Power_Signals Yes, S3 Table 10-1)
  output            m_syscoreq, input m_syscoack,      // S7 A15.6, tied LOW (S3 §10.5)
  input             m_acvalid, output m_acready, input [AW-1:0] m_acaddr, input [3:0] m_acvmidext,
  input             m_acwakeup,                        // AC channel: never enabled (SYSCOREQ LOW)
  output            m_crvalid, input m_crready,        // CR channel: never used
  output [5:0]      m_awatop,                          // S7 A6.2: 0x00 = not an atomic transaction
  output [3:0]      m_awpbha, output [3:0] m_arpbha,   // S7 A10.2 (S3 §3.4.1 ARPBHAS / AWPBHAS)
  output [1:0]      m_awtagop, output [1:0] m_artagop, // S7 Table A12.9: 0b00 = Invalid (no MTE tags)
  output [(DW+127)/128*4-1:0] m_wtag, output [(DW+127)/128-1:0] m_wtagupdate,
  input  [(DW+127)/128*4-1:0] m_rtag,
  output [10:0]     m_awstashnid, output m_awstashniden
);
  localparam BB = DW / 8;
  // ---------------- ID remap (id_remap = 1) / pass-through (id_remap = 0) (declared before the AW/AR assigns that use ar_free / aw_free)
  localparam PW = (NID <= 1) ? 1 : $clog2(NID);
  reg [NID-1:0] rbusy, wbusy;
  reg [IDW-1:0] rorig [0:NID-1];
  reg [IDW-1:0] worig [0:NID-1];
  reg [PW-1:0]  rnext, wnext;
  wire ar_free = !id_remap || !rbusy[rnext];
  wire aw_free = !id_remap || !wbusy[wnext];
  // cache line sized and Regular: (len+1) beats of the full bus width = one line, INCR, address line aligned
  wire aw_line = ((s_awlen + 1) * (1 << s_awsize) == LINE_BYTES) && ((1 << s_awsize) == BB) &&
                 (s_awburst == 2'b01) && (s_awaddr % LINE_BYTES == 0);

  assign m_awaddr = s_awaddr; assign m_awlen = s_awlen; assign m_awsize = s_awsize;
  assign m_awburst = s_awburst; assign m_awlock = s_awlock; assign m_awqos = s_awqos;
  assign m_awprot = {s_awprot[2], NONSECURE ? 1'b1 : s_awprot[1], s_awprot[0]};
  assign m_awcache  = 4'b1111;
  assign m_awsnoop  = stash_en ? (aw_line ? 4'b1001 : 4'b1000) : (aw_line ? 4'b0001 : 4'b0000);
  assign m_awstashlpiden = stash_en;
  assign m_awstashlpid   = stash_en ? stash_lpid : 5'd0;
  assign m_awdomain = 2'b01;
  assign m_awvalid = s_awvalid && aw_free; assign s_awready = m_awready && aw_free;
  assign m_wdata = s_wdata; assign m_wstrb = s_wstrb; assign m_wlast = s_wlast; assign m_wvalid = s_wvalid;
  assign s_wready = m_wready;
  assign m_araddr = s_araddr; assign m_arlen = s_arlen; assign m_arsize = s_arsize;
  assign m_arburst = s_arburst; assign m_arlock = s_arlock; assign m_arqos = s_arqos;
  assign m_arprot = {s_arprot[2], NONSECURE ? 1'b1 : s_arprot[1], s_arprot[0]};
  assign m_arcache  = 4'b1111;
  assign m_arsnoop  = 4'b0000;
  assign m_ardomain = 2'b01;
  assign m_arvalid = s_arvalid && ar_free; assign s_arready = m_arready && ar_free;
  // ---------------- tie-offs (M37) and the never-enabled DVM channels
  assign m_syscoreq = 1'b0;
  assign m_acready  = 1'b0;
  assign m_crvalid  = 1'b0;
  assign m_awatop   = 6'd0;
  assign m_awpbha   = 4'd0; assign m_arpbha = 4'd0;
  assign m_awtagop  = 2'b00; assign m_artagop = 2'b00;
  assign m_wtag = {((DW+127)/128*4){1'b0}}; assign m_wtagupdate = {((DW+127)/128){1'b0}};
  assign m_awstashnid = 11'd0; assign m_awstashniden = 1'b0;
  wire rb = id_remap && reorder;                 // reorder buffer active
  assign m_arid = id_remap ? rnext : s_arid;     // both zero-extended to MIDW (unsigned)
  assign m_awid = id_remap ? wnext : s_awid;
  // order check: the remapped IDs must come back in issue order (FIFO of issued IDs)
  reg [PW-1:0] rfifo [0:NID-1];
  reg [PW-1:0] wfifo [0:NID-1];
  reg [PW-1:0] rf_h, rf_t, wf_h, wf_t;
  integer err_order, n_remap_ar, n_remap_aw, n_ooo_r, n_ooo_w, n_dvm, i_, rf_n, wf_n;
  reg ooo_, ooo_hit_;
  // ---------------- reorder buffer (rb): one slot per pool ID
  reg [NID-1:0]  rbuf_full, wbuf_v;              // R: whole transaction received; B: response received
  reg [DW-1:0]   rbuf_data [0:NID*MAXBEATS-1];
  reg [1:0]      rbuf_resp [0:NID*MAXBEATS-1];  // RRESP of every beat (S7 A3.3.2: may differ per beat)
  reg [1:0]      wbuf_resp [0:NID-1];
  reg [7:0]      rbuf_n    [0:NID-1];            // beats received
  reg [7:0]      rbuf_in   [0:NID-1];            // beat index of the next beat to deliver (per ID, reset at delivery end)
  reg [7:0]      rd_beat;                        // delivery beat pointer of the head transaction
  wire [PW-1:0]  rhead = rfifo[rf_h];
  wire [PW-1:0]  whead = wfifo[wf_h];
  wire rhead_v = rb && (rf_n != 0) && rbuf_full[rhead];     // rf_n: entries in rfifo (h == t when full)
  wire whead_v = rb && (wf_n != 0) && wbuf_v[whead];
  // subordinate-side responses: pass-through, or from the buffer when rb
  assign s_rvalid = rb ? rhead_v : m_rvalid;
  assign s_rdata  = rb ? rbuf_data[rhead * MAXBEATS + rd_beat] : m_rdata;
  assign s_rresp  = rb ? rbuf_resp[rhead * MAXBEATS + rd_beat] : m_rresp;
  assign s_rlast  = rb ? (rd_beat + 1 == rbuf_n[rhead]) : m_rlast;
  assign s_rid    = id_remap ? (rb ? rorig[rhead] : rorig[m_rid[PW-1:0]]) : m_rid[IDW-1:0];
  assign m_rready = rb ? 1'b1 : s_rready;        // the buffer slot of an outstanding ID is free by construction
  assign s_bvalid = rb ? whead_v : m_bvalid;
  assign s_bresp  = rb ? wbuf_resp[whead] : m_bresp;
  assign s_bid    = id_remap ? (rb ? worig[whead] : worig[m_bid[PW-1:0]]) : m_bid[IDW-1:0];
  assign m_bready = rb ? 1'b1 : s_bready;
  // ---------------- AWAKEUP (M36): register, high while anything is pending or outstanding
  reg awakeup_r; integer out_r, out_w;           // outstanding reads (AR..last R) / writes (AW..B) on the ACP side
  wire pending = s_arvalid || s_awvalid || s_wvalid;
  assign m_awakeup = awakeup_r;
  always @(posedge clk) begin
    if (!rstn) begin
      awakeup_r <= 1'b0; out_r = 0; out_w = 0; n_dvm = 0;
    end else begin
      if (m_arvalid && m_arready) out_r = out_r + 1;
      if (m_rvalid && m_rready && m_rlast) out_r = out_r - 1;
      if (m_awvalid && m_awready) out_w = out_w + 1;
      if (m_bvalid && m_bready) out_w = out_w - 1;
      awakeup_r <= pending || (out_r + out_w) != 0;
      if (m_acvalid) n_dvm = n_dvm + 1;
    end
  end
  always @(posedge clk) begin
    if (!rstn) begin
      rbusy <= {NID{1'b0}}; wbusy <= {NID{1'b0}}; rnext <= 0; wnext <= 0;
      rf_h <= 0; rf_t <= 0; wf_h <= 0; wf_t <= 0;
      err_order = 0; n_remap_ar = 0; n_remap_aw = 0; n_ooo_r = 0; n_ooo_w = 0; rf_n <= 0; wf_n <= 0;
      ooo_ = 0; ooo_hit_ = 0;
      rbuf_full <= {NID{1'b0}}; wbuf_v <= {NID{1'b0}}; rd_beat <= 0;
      for (i_ = 0; i_ < NID; i_ = i_ + 1) begin rbuf_n[i_] <= 0; rbuf_in[i_] <= 0; end
    end else if (id_remap) begin
      // rfifo / wfifo occupancy (h == t both when empty and when full): registers, one update per edge
      rf_n <= rf_n + (m_arvalid && m_arready ? 1 : 0)
                   - ((rb ? (s_rvalid && s_rready && s_rlast) : (m_rvalid && m_rready && m_rlast)) ? 1 : 0);
      wf_n <= wf_n + (m_awvalid && m_awready ? 1 : 0)
                   - ((rb ? (s_bvalid && s_bready) : (m_bvalid && m_bready)) ? 1 : 0);
      if (m_arvalid && m_arready) begin
        rorig[rnext] <= s_arid; rfifo[rf_t] <= rnext; rf_t <= rf_t + 1'b1; rnext <= rnext + 1'b1;
        n_remap_ar = n_remap_ar + 1;
      end
      if (m_awvalid && m_awready) begin
        worig[wnext] <= s_awid; wfifo[wf_t] <= wnext; wf_t <= wf_t + 1'b1; wnext <= wnext + 1'b1;
        n_remap_aw = n_remap_aw + 1;
      end
      if (!rb) begin
        // pass-through: responses must arrive in issue order
        if (m_rvalid && m_rready && m_rlast) begin
          if (m_rid[PW-1:0] != rfifo[rf_h]) err_order = err_order + 1;
          rf_h <= rf_h + 1'b1;
        end
        if (m_bvalid && m_bready) begin
          if (m_bid[PW-1:0] != wfifo[wf_h]) err_order = err_order + 1;
          wf_h <= wf_h + 1'b1;
        end
        // busy bits: set at the request handshake, cleared at the last response (both in one update)
        for (i_ = 0; i_ < NID; i_ = i_ + 1) begin
          rbusy[i_] <= (rbusy[i_] && !(m_rvalid && m_rready && m_rlast && m_rid[PW-1:0] == i_))
                       || (m_arvalid && m_arready && rnext == i_);
          wbusy[i_] <= (wbusy[i_] && !(m_bvalid && m_bready && m_bid[PW-1:0] == i_))
                       || (m_awvalid && m_awready && wnext == i_);
        end
      end else begin
        // reorder buffer: accept every ACP response into its ID's slot
        if (m_rvalid && m_rready) begin
          rbuf_data[m_rid[PW-1:0] * MAXBEATS + rbuf_in[m_rid[PW-1:0]]] <= m_rdata;
          rbuf_resp[m_rid[PW-1:0] * MAXBEATS + rbuf_in[m_rid[PW-1:0]]] <= m_rresp;
          rbuf_in[m_rid[PW-1:0]] <= rbuf_in[m_rid[PW-1:0]] + 1'b1;
          if (m_rlast) begin
            rbuf_full[m_rid[PW-1:0]] <= 1'b1;
            rbuf_n[m_rid[PW-1:0]] <= rbuf_in[m_rid[PW-1:0]] + 1'b1;
            // out of issue order = an older issued read (earlier in rfifo) has not completed yet
            ooo_ = 0;
            for (i_ = 0; i_ < NID; i_ = i_ + 1)
              if (i_ < rf_n && !ooo_hit_) begin
                if (rfifo[rf_h + i_[PW-1:0]] == m_rid[PW-1:0]) ooo_hit_ = 1;
                else if (!rbuf_full[rfifo[rf_h + i_[PW-1:0]]]) ooo_ = 1;
              end
            ooo_hit_ = 0;
            if (ooo_) n_ooo_r = n_ooo_r + 1;
          end
        end
        if (m_bvalid && m_bready) begin
          wbuf_v[m_bid[PW-1:0]] <= 1'b1; wbuf_resp[m_bid[PW-1:0]] <= m_bresp;
          ooo_ = 0;
          for (i_ = 0; i_ < NID; i_ = i_ + 1)
            if (i_ < wf_n && !ooo_hit_) begin
              if (wfifo[wf_h + i_[PW-1:0]] == m_bid[PW-1:0]) ooo_hit_ = 1;
              else if (!wbuf_v[wfifo[wf_h + i_[PW-1:0]]]) ooo_ = 1;
            end
          ooo_hit_ = 0;
          if (ooo_) n_ooo_w = n_ooo_w + 1;
        end
        // deliver the head of each FIFO once its slot is complete
        if (s_rvalid && s_rready) begin
          if (s_rlast) begin
            rbuf_full[rhead] <= 1'b0; rbuf_in[rhead] <= 0; rd_beat <= 0; rf_h <= rf_h + 1'b1;
          end else rd_beat <= rd_beat + 1'b1;
        end
        if (s_bvalid && s_bready) begin wbuf_v[whead] <= 1'b0; wf_h <= wf_h + 1'b1; end
        // busy bits: set at the request handshake, cleared when the buffered response has been delivered
        for (i_ = 0; i_ < NID; i_ = i_ + 1) begin
          rbusy[i_] <= (rbusy[i_] && !(s_rvalid && s_rready && s_rlast && rhead == i_))
                       || (m_arvalid && m_arready && rnext == i_);
          wbusy[i_] <= (wbusy[i_] && !(s_bvalid && s_bready && whead == i_))
                       || (m_awvalid && m_awready && wnext == i_);
        end
      end
    end
  end
endmodule
