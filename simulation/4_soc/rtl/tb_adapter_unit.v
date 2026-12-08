// Unit test of flow/acp/ace5lite_adapter.v alone (Vivado xsim through flow/acp/test/adapter_unit.sh; no AMD IP needed): an independent check of every
// claim the adapter makes, with a reference written from the documents, not from the adapter's code.
//   manager side (what the HLS m_axi would send): random reads / writes on 4 original IDs, up to MAXOUT outstanding;
//   subordinate side (a stand-in for the ACP): random READY, random latency per transaction and, with +OOO=1,
//   responses to different IDs in random order (same-ID order always kept, S7 A5.3); per-beat RRESP varies.
// Checks (each counted in its own error counter; the run passes only if every counter is 0):
//   enc   AxSNOOP / AxDOMAIN / AxCACHE / AxPROT of every request vs the reference below (S7 Tables A7.3/A7.4, A8.5.1,
//         A4.4; S3 §10.3); stash codes 0b1001 / 0b1000 + AWSTASHLPIDEN/AWSTASHLPID (S7 A8.7.4)
//   pass  address, length, size, burst, W data / strobe / last unchanged, in order
//   tie   AWATOP, AxPBHA, AxTAGOP, WTAG, WTAGUPDATE, AWSTASHNID(EN), SYSCOREQ, ACREADY, CRVALID = 0 (M37)
//   sid   with ID remap: never two outstanding ACP transactions on one ID (S3 §10.4)
//   resp  every response reaches the manager side on its original ID, in that ID's issue order, with the right data,
//         the right RRESP of every beat and RLAST on the last beat (S7 A5.3 same-ID ordering)
//   vld   AXI VALID stability on the ACP side: once VALID is high without READY it stays high, payload unchanged
//   wake  AWAKEUP: stays high while an ACP request waits (S7 A14.1.1), and is high whenever a transaction is
//         outstanding (the adapter's own claim, M36)
//   strb  a WriteUniqueFull(Stash) whose W beats do not all have every strobe set (S7 A8.5.1, S3 Table 10-6) --
//         the adapter decides at AW time, so only the manager can guarantee this; reported, not a pass condition
//         unless +STRB_STRICT=1
// plusargs: +REMAP=0|1 +REORDER=0|1 +OOO=0|1 +STASH=-1|core +N=<transactions per direction> +SEED=<n>
//           +PARTIAL=1 (some writes with partial strobes) +EXPECT_FAIL=1 (negative control: pass = some resp error)
`timescale 1ns/1ps
module tb_adapter_unit;
  localparam IDW = 2, MIDW = 5, NID = 8, AW = 64, DW = 256, BB = DW / 8, MAXOUT = 12;
  reg clk = 0, rstn = 0;
  always #5 clk = ~clk;
  integer remap, reorder, ooo, stash, N, seed, partial, expect_fail, strb_strict;
  initial begin
    if (!$value$plusargs("REMAP=%d", remap)) remap = 0;
    if (!$value$plusargs("REORDER=%d", reorder)) reorder = 0;
    if (!$value$plusargs("OOO=%d", ooo)) ooo = 0;
    if (!$value$plusargs("STASH=%d", stash)) stash = -1;
    if (!$value$plusargs("N=%d", N)) N = 400;
    if (!$value$plusargs("SEED=%d", seed)) seed = 1;
    if (!$value$plusargs("PARTIAL=%d", partial)) partial = 0;
    if (!$value$plusargs("EXPECT_FAIL=%d", expect_fail)) expect_fail = 0;
    if (!$value$plusargs("STRB_STRICT=%d", strb_strict)) strb_strict = 0;
  end
  // ---------------- DUT ports
  reg  [IDW-1:0] s_awid, s_arid; reg [AW-1:0] s_awaddr, s_araddr; reg [7:0] s_awlen, s_arlen;
  reg  [2:0] s_awsize, s_arsize; reg [1:0] s_awburst, s_arburst; reg [2:0] s_awprot, s_arprot;
  reg  s_awvalid = 0, s_arvalid = 0, s_wvalid = 0, s_wlast = 0, s_bready = 0, s_rready = 0;
  reg  [DW-1:0] s_wdata; reg [BB-1:0] s_wstrb;
  wire s_awready, s_arready, s_wready, s_bvalid, s_rvalid, s_rlast;
  wire [IDW-1:0] s_bid, s_rid; wire [1:0] s_bresp, s_rresp; wire [DW-1:0] s_rdata;
  wire [MIDW-1:0] m_awid, m_arid; wire [AW-1:0] m_awaddr, m_araddr; wire [7:0] m_awlen, m_arlen;
  wire [2:0] m_awsize, m_arsize, m_awprot, m_arprot; wire [1:0] m_awburst, m_arburst, m_awdomain, m_ardomain;
  wire [0:0] m_awlock, m_arlock; wire [3:0] m_awcache, m_arcache, m_awqos, m_arqos, m_awsnoop, m_arsnoop;
  wire m_awvalid, m_arvalid, m_wvalid, m_wlast, m_bready, m_rready, m_awstashlpiden; wire [4:0] m_awstashlpid;
  wire [DW-1:0] m_wdata; wire [BB-1:0] m_wstrb;
  reg  m_awready = 0, m_arready = 0, m_wready = 0, m_bvalid = 0, m_rvalid = 0, m_rlast = 0;
  reg  [MIDW-1:0] m_bid, m_rid; reg [1:0] m_bresp, m_rresp; reg [DW-1:0] m_rdata;
  wire m_awakeup, m_syscoreq, m_acready, m_crvalid, m_awstashniden;
  wire [5:0] m_awatop; wire [3:0] m_awpbha, m_arpbha; wire [1:0] m_awtagop, m_artagop;
  wire [7:0] m_wtag; wire [1:0] m_wtagupdate; wire [10:0] m_awstashnid;
  ace5lite_adapter #(.IDW(IDW), .MIDW(MIDW), .NID(NID), .AW(AW), .DW(DW)) dut (
    .clk(clk), .rstn(rstn), .id_remap(remap[0]), .reorder(reorder[0]),
    .stash_en(stash >= 0), .stash_lpid(stash[4:0]),
    .s_awid(s_awid), .s_awaddr(s_awaddr), .s_awlen(s_awlen), .s_awsize(s_awsize), .s_awburst(s_awburst),
    .s_awlock(1'b0), .s_awcache(4'b0011), .s_awprot(s_awprot), .s_awqos(4'd0), .s_awvalid(s_awvalid),
    .s_awready(s_awready), .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_wlast(s_wlast), .s_wvalid(s_wvalid),
    .s_wready(s_wready), .s_bid(s_bid), .s_bresp(s_bresp), .s_bvalid(s_bvalid), .s_bready(s_bready),
    .s_arid(s_arid), .s_araddr(s_araddr), .s_arlen(s_arlen), .s_arsize(s_arsize), .s_arburst(s_arburst),
    .s_arlock(1'b0), .s_arcache(4'b0011), .s_arprot(s_arprot), .s_arqos(4'd0), .s_arvalid(s_arvalid),
    .s_arready(s_arready), .s_rid(s_rid), .s_rdata(s_rdata), .s_rresp(s_rresp), .s_rlast(s_rlast),
    .s_rvalid(s_rvalid), .s_rready(s_rready),
    .m_awid(m_awid), .m_awaddr(m_awaddr), .m_awlen(m_awlen), .m_awsize(m_awsize), .m_awburst(m_awburst),
    .m_awlock(m_awlock), .m_awcache(m_awcache), .m_awprot(m_awprot), .m_awqos(m_awqos), .m_awsnoop(m_awsnoop),
    .m_awdomain(m_awdomain), .m_awvalid(m_awvalid), .m_awready(m_awready),
    .m_awstashlpiden(m_awstashlpiden), .m_awstashlpid(m_awstashlpid),
    .m_wdata(m_wdata), .m_wstrb(m_wstrb), .m_wlast(m_wlast), .m_wvalid(m_wvalid), .m_wready(m_wready),
    .m_bid(m_bid), .m_bresp(m_bresp), .m_bvalid(m_bvalid), .m_bready(m_bready),
    .m_arid(m_arid), .m_araddr(m_araddr), .m_arlen(m_arlen), .m_arsize(m_arsize), .m_arburst(m_arburst),
    .m_arlock(m_arlock), .m_arcache(m_arcache), .m_arprot(m_arprot), .m_arqos(m_arqos), .m_arsnoop(m_arsnoop),
    .m_ardomain(m_ardomain), .m_arvalid(m_arvalid), .m_arready(m_arready),
    .m_rid(m_rid), .m_rdata(m_rdata), .m_rresp(m_rresp), .m_rlast(m_rlast), .m_rvalid(m_rvalid), .m_rready(m_rready),
    .m_awakeup(m_awakeup), .m_syscoreq(m_syscoreq), .m_syscoack(1'b0), .m_acvalid(1'b0), .m_acready(m_acready),
    .m_acaddr({AW{1'b0}}), .m_acvmidext(4'd0), .m_acwakeup(1'b0), .m_crvalid(m_crvalid), .m_crready(1'b0),
    .m_awatop(m_awatop), .m_awpbha(m_awpbha), .m_arpbha(m_arpbha), .m_awtagop(m_awtagop), .m_artagop(m_artagop),
    .m_wtag(m_wtag), .m_wtagupdate(m_wtagupdate), .m_rtag(8'd0), .m_awstashnid(m_awstashnid),
    .m_awstashniden(m_awstashniden));

  // ---------------- reference (written from the documents)
  // a write is "cache line sized and Regular" (S7 A8.5.1, A3.1.8, A8.2; DSU line = 64 B): Size x Length = 64,
  // Size = bus width when Length > 1, INCR (or WRAP; the adapter is allowed to be conservative for WRAP: see wrap_ok),
  // INCR start address aligned to the 64-byte container
  function ref_full; input [AW-1:0] a; input [7:0] len; input [2:0] size; input [1:0] burst;
    begin ref_full = ((len + 1) * (1 << size) == 64) && ((1 << size) == BB) && burst == 2'b01 && a[5:0] == 0; end
  endfunction
  function [DW-1:0] dat; input [AW-1:0] a; input [7:0] beat;
    reg [31:0] w; integer k;
    begin w = a[31:0] ^ ({24'd0, beat} * 32'h9E3779B9) ^ 32'h5A5A1234; for (k = 0; k < 8; k = k + 1) dat[32*k +: 32] = w + k; end
  endfunction
  function [1:0] rsp; input [AW-1:0] a; input [7:0] beat;   // per-beat RRESP: OKAY or SLVERR, varies per beat
    begin rsp = (resp_vary && (a[8] ^ a[10] ^ beat[0])) ? 2'b10 : 2'b00; end
  endfunction
  // ---------------- error counters
  integer resp_vary;
  initial if (!$value$plusargs("RESP_VARY=%d", resp_vary)) resp_vary = 1;
  integer e_prot = 0, expect_ns, e_rresp = 0;
  initial if (!$value$plusargs("EXPECT_NS=%d", expect_ns)) expect_ns = 1;
  integer e_enc = 0, e_pass = 0, e_tie = 0, e_sid = 0, e_resp = 0, e_vld = 0, e_wake = 0, n_strb = 0;
  integer n_ooo_sent = 0, cyc = 0, n_rdone = 0, n_bdone = 0, n_full = 0, n_ptl = 0;
  always @(posedge clk) cyc <= cyc + 1;

  // ---------------- manager side: expected queues per original ID (issue order), and the in-order request logs
  localparam Q = 4096;
  reg [AW-1:0] rq_a [0:3][0:Q-1]; reg [7:0] rq_l [0:3][0:Q-1]; integer rq_h [0:3], rq_t [0:3];
  reg [AW-1:0] wq_a [0:3][0:Q-1]; integer wq_h [0:3], wq_t [0:3];
  // in-order log of manager-side requests for the pass-through check at the ACP side
  reg [AW-1:0] lar_a [0:Q-1]; reg [7:0] lar_l [0:Q-1]; reg [2:0] lar_s [0:Q-1]; reg [1:0] lar_b [0:Q-1]; reg [2:0] lar_p [0:Q-1];
  reg [AW-1:0] law_a [0:Q-1]; reg [7:0] law_l [0:Q-1]; reg [2:0] law_s [0:Q-1]; reg [1:0] law_b [0:Q-1]; reg [2:0] law_p [0:Q-1];
  reg [BB-1:0] law_strb [0:Q-1];  // strobe used for every beat of that write
  integer lar_t = 0, lar_h = 0, law_t = 0, law_h = 0;
  integer i;
  initial for (i = 0; i < 4; i = i + 1) begin rq_h[i] = 0; rq_t[i] = 0; wq_h[i] = 0; wq_t[i] = 0; end
  integer out_m = 0;   // manager-side outstanding (reads + writes)
  integer n_ar = 0, n_aw = 0, n_wsent = 0;

  // AR issuer
  reg [AW-1:0] a; integer kind, idr;
  always @(posedge clk) if (rstn) begin
    if (s_arvalid && s_arready) s_arvalid <= 0;
    if ((!s_arvalid || s_arready) && n_ar < N && rq_outstanding(1'b0) < MAXOUT && ($random(seed) & 3) != 0) begin
      n_ar = n_ar + 1;
      idr = $random(seed) & 3; kind = $random(seed) & 3;
      a = {$random(seed)} % 4096 * 64 + 64'h8000_0000;
      s_arid <= idr; s_araddr <= (kind == 3) ? a + 32 : a; s_arlen <= (kind == 3) ? 0 : 1;
      s_arsize <= 5; s_arburst <= (kind == 2) ? 2'b10 : 2'b01; s_arprot <= $random(seed);
      s_arvalid <= 1;
      rq_a[idr][rq_t[idr] % Q] = (kind == 3) ? a + 32 : a; rq_l[idr][rq_t[idr] % Q] = (kind == 3) ? 0 : 1;
      rq_t[idr] = rq_t[idr] + 1;
    end
  end
  function integer rq_outstanding; input dummy; integer k; begin rq_outstanding = 0; for (k = 0; k < 4; k = k + 1) rq_outstanding = rq_outstanding + rq_t[k] - rq_h[k]; end endfunction
  // log at the manager-side handshake
  always @(posedge clk) if (rstn && s_arvalid && s_arready) begin
    lar_a[lar_t % Q] = s_araddr; lar_l[lar_t % Q] = s_arlen; lar_s[lar_t % Q] = s_arsize; lar_b[lar_t % Q] = s_arburst;
    lar_p[lar_t % Q] = s_arprot; lar_t = lar_t + 1;
  end
  // R checker (manager side)
  integer rbeat [0:3]; initial for (i = 0; i < 4; i = i + 1) rbeat[i] = 0;
  always @(posedge clk) if (rstn) begin
    s_rready <= ($random(seed) % 4) != 0;
    if (s_rvalid && s_rready) begin
      if (rq_h[s_rid] == rq_t[s_rid]) e_resp = e_resp + 1;
      else begin
        if (s_rdata !== dat(rq_a[s_rid][rq_h[s_rid] % Q], rbeat[s_rid])) e_resp = e_resp + 1;
        if (s_rresp !== rsp(rq_a[s_rid][rq_h[s_rid] % Q], rbeat[s_rid])) begin e_resp = e_resp + 1; e_rresp = e_rresp + 1; end
        if (s_rlast !== (rbeat[s_rid] == rq_l[s_rid][rq_h[s_rid] % Q])) e_resp = e_resp + 1;
        if (s_rlast) begin rbeat[s_rid] = 0; rq_h[s_rid] = rq_h[s_rid] + 1; n_rdone = n_rdone + 1; end
        else rbeat[s_rid] = rbeat[s_rid] + 1;
      end
    end
  end
  // AW + W issuer: the W beats of a write follow its AW (W may start in the same cycle as AW)
  integer idw, wkind, wbeats_left = 0; reg [AW-1:0] wa_cur; reg [BB-1:0] wstrb_cur; integer wb = 0, wlen_cur = 0;
  reg [AW-1:0] pend_a [0:Q-1]; reg [7:0] pend_l [0:Q-1]; reg [BB-1:0] pend_s [0:Q-1]; integer pend_h = 0, pend_t = 0;
  always @(posedge clk) if (rstn) begin
    if (s_awvalid && s_awready) s_awvalid <= 0;
    if ((!s_awvalid || s_awready) && n_aw < N && wq_outstanding(1'b0) < MAXOUT && ($random(seed) & 3) != 0
        && pend_t - pend_h < 4) begin
      n_aw = n_aw + 1;
      idw = $random(seed) & 3; wkind = {$random(seed)} % 6;
      a = {$random(seed)} % 4096 * 64 + 64'h9000_0000;
      s_awid <= idw; s_awprot <= $random(seed); s_awvalid <= 1;
      // 0,1,2: full line INCR (WriteUniqueFull); 3: 32-byte single beat; 4: 64-byte WRAP from the upper half
      // (legal for the ACP, S3 Table 10-6); 5: 32-byte as 2 beats of 16 B (S3 Table 10-6)
      case (wkind)
        3: begin s_awaddr <= a + 32; s_awlen <= 0; s_awsize <= 5; s_awburst <= 2'b01; pend_a[pend_t % Q] = a + 32; pend_l[pend_t % Q] = 0; end
        4: begin s_awaddr <= a + 32; s_awlen <= 1; s_awsize <= 5; s_awburst <= 2'b10; pend_a[pend_t % Q] = a + 32; pend_l[pend_t % Q] = 1; end
        5: begin s_awaddr <= a; s_awlen <= 1; s_awsize <= 4; s_awburst <= 2'b01; pend_a[pend_t % Q] = a; pend_l[pend_t % Q] = 1; end
        default: begin s_awaddr <= a; s_awlen <= 1; s_awsize <= 5; s_awburst <= 2'b01; pend_a[pend_t % Q] = a; pend_l[pend_t % Q] = 1; end
      endcase
      pend_s[pend_t % Q] = (partial != 0 && ($random(seed) & 7) == 0) ? {$random(seed), $random(seed)} : {BB{1'b1}};
      if (wkind == 5) pend_s[pend_t % Q] = pend_s[pend_t % Q] & {16'd0, 16'hFFFF};   // 16-byte beats: low half lanes
      wq_a[idw][wq_t[idw] % Q] = pend_a[pend_t % Q]; wq_t[idw] = wq_t[idw] + 1;
      pend_t = pend_t + 1;
    end
    // W beats, in AW order (a beat may be presented before its AW handshake, as AXI allows)
    if (s_wvalid && s_wready) begin
      n_wsent = n_wsent + 1; s_wvalid <= 0;
      if (s_wlast) begin pend_h = pend_h + 1; wb = 0; end else wb = wb + 1;
    end
    if ((!s_wvalid || s_wready) && pend_h < pend_t && ($random(seed) % 3) != 0) begin
      s_wdata <= dat(pend_a[pend_h % Q], wb); s_wstrb <= pend_s[pend_h % Q]; s_wlast <= (wb == pend_l[pend_h % Q]);
      s_wvalid <= 1;
    end
  end
  function integer wq_outstanding; input dummy; integer k; begin wq_outstanding = 0; for (k = 0; k < 4; k = k + 1) wq_outstanding = wq_outstanding + wq_t[k] - wq_h[k]; end endfunction
  always @(posedge clk) if (rstn && s_awvalid && s_awready) begin
    law_a[law_t % Q] = s_awaddr; law_l[law_t % Q] = s_awlen; law_s[law_t % Q] = s_awsize; law_b[law_t % Q] = s_awburst;
    law_p[law_t % Q] = s_awprot; law_t = law_t + 1;
  end
  // B checker
  always @(posedge clk) if (rstn) begin
    s_bready <= ($random(seed) % 4) != 0;
    if (s_bvalid && s_bready) begin
      if (wq_h[s_bid] == wq_t[s_bid]) e_resp = e_resp + 1;
      else begin
        if (s_bresp !== rsp(wq_a[s_bid][wq_h[s_bid] % Q], 8'd0)) e_resp = e_resp + 1;
        wq_h[s_bid] = wq_h[s_bid] + 1; n_bdone = n_bdone + 1;
      end
    end
  end

  // ---------------- subordinate side (ACP stand-in)
  localparam P = 64;
  reg [AW-1:0] pr_a [0:P-1]; reg [7:0] pr_l [0:P-1]; reg [MIDW-1:0] pr_id [0:P-1]; integer pr_due [0:P-1], pr_seq [0:P-1];
  reg pr_v [0:P-1];
  reg [AW-1:0] pw_a [0:P-1]; reg [MIDW-1:0] pw_id [0:P-1]; integer pw_due [0:P-1], pw_seq [0:P-1]; reg pw_v [0:P-1];
  initial for (i = 0; i < P; i = i + 1) begin pr_v[i] = 0; pw_v[i] = 0; end
  integer seq = 0, n_out_r = 0, n_out_w = 0;
  integer outid_r [0:31], outid_w [0:31]; initial for (i = 0; i < 32; i = i + 1) begin outid_r[i] = 0; outid_w[i] = 0; end
  // AW queue waiting for W beats (ACP side)
  reg [AW-1:0] wa_q [0:Q-1]; reg [7:0] wl_q [0:Q-1]; reg [MIDW-1:0] wid_q [0:Q-1]; reg full_q [0:Q-1]; integer wa_h = 0, wa_t = 0, wbeat = 0;
  integer k, sel, cand, slot, rb_beat = 0, rsel = -1, bseq = -1;
  reg [3:0] exp_snoop; reg isfull;
  always @(posedge clk) if (rstn) begin
    m_arready <= ($random(seed) % 3) != 0;
    m_awready <= ($random(seed) % 3) != 0;
    // ---- AR accepted
    if (m_arvalid && m_arready) begin
      begin   // the adapter is combinational on AR: the manager-side request is the one at this same handshake
        if (!(s_arvalid && s_arready)) e_pass = e_pass + 1;
        if (m_araddr !== s_araddr || m_arlen !== s_arlen || m_arsize !== s_arsize
            || m_arburst !== s_arburst) e_pass = e_pass + 1;
        // ReadOnce = ARSNOOP 0b0000 + Shareable domain (S7 Table A7.4); Write-Back RW-allocate (S7 Table A4.4)
        if (m_arsnoop !== 4'b0000 || m_ardomain !== 2'b01 || m_arcache !== 4'b1111) e_enc = e_enc + 1;
        if (m_arprot !== (expect_ns ? (s_arprot | 3'b010) : s_arprot)) e_prot = e_prot + 1;
      end
      if (m_arpbha !== 0 || m_artagop !== 0) e_tie = e_tie + 1;
      if (remap && outid_r[m_arid] != 0) e_sid = e_sid + 1;
      outid_r[m_arid] = outid_r[m_arid] + 1;
      slot = -1; for (k = 0; k < P; k = k + 1) if (!pr_v[k] && slot < 0) slot = k;
      pr_v[slot] = 1; pr_a[slot] = m_araddr; pr_l[slot] = m_arlen; pr_id[slot] = m_arid;
      pr_due[slot] = cyc + 1 + {$random(seed)} % 24; pr_seq[slot] = seq; seq = seq + 1; n_out_r = n_out_r + 1;
    end
    // ---- R: pick a transaction, send all its beats
    if (m_rvalid && m_rready) begin
      if (m_rlast) begin m_rvalid <= 0; pr_v[rsel] = 0; outid_r[pr_id[rsel]] = outid_r[pr_id[rsel]] - 1; n_out_r = n_out_r - 1; rsel = -1; rb_beat = 0; end
      else begin rb_beat = rb_beat + 1; m_rdata <= dat(pr_a[rsel], rb_beat); m_rresp <= rsp(pr_a[rsel], rb_beat); m_rlast <= (rb_beat == pr_l[rsel]); end
    end
    if (rsel < 0 || (m_rvalid && m_rready && m_rlast)) begin
      sel = -1;
      for (k = 0; k < P; k = k + 1) if (pr_v[k] && !(k == rsel && m_rlast) && cyc >= pr_due[k]) begin
        // eligible only if no older outstanding read on the same ACP ID (same-ID order, S7 A5.3)
        cand = 1;
        for (i = 0; i < P; i = i + 1) if (pr_v[i] && i != k && pr_id[i] == pr_id[k] && pr_seq[i] < pr_seq[k]) cand = 0;
        if (!ooo) for (i = 0; i < P; i = i + 1) if (pr_v[i] && i != k && pr_seq[i] < pr_seq[k] && !(i == rsel && m_rlast)) cand = 0;
        if (cand && (sel < 0 || (ooo ? ($random(seed) & 1) : pr_seq[k] < pr_seq[sel]))) sel = k;
      end
      if (sel >= 0 && !(m_rvalid && m_rready && m_rlast && sel == rsel)) begin
        for (i = 0; i < P; i = i + 1) if (pr_v[i] && pr_seq[i] < pr_seq[sel]) begin n_ooo_sent = n_ooo_sent + 1; i = P; end
        rsel = sel; rb_beat = 0;
        m_rvalid <= 1; m_rid <= pr_id[sel]; m_rdata <= dat(pr_a[sel], 0); m_rresp <= rsp(pr_a[sel], 0); m_rlast <= (pr_l[sel] == 0);
      end
    end
    // ---- AW accepted
    if (m_awvalid && m_awready) begin
      begin
        if (!(s_awvalid && s_awready)) e_pass = e_pass + 1;
        if (m_awaddr !== s_awaddr || m_awlen !== s_awlen || m_awsize !== s_awsize
            || m_awburst !== s_awburst) e_pass = e_pass + 1;
        isfull = ref_full(s_awaddr, s_awlen, s_awsize, s_awburst);
        if (isfull) n_full = n_full + 1; else n_ptl = n_ptl + 1;
        // WriteUniqueFull 0b0001 / WriteUniquePtl 0b0000 (S7 Table A7.3, 4-bit AWSNOOP); stash 0b1001 / 0b1000
        exp_snoop = (stash >= 0) ? (isfull ? 4'b1001 : 4'b1000) : (isfull ? 4'b0001 : 4'b0000);
        if (m_awsnoop !== exp_snoop || m_awdomain !== 2'b01 || m_awcache !== 4'b1111) e_enc = e_enc + 1;
        if (m_awprot !== (expect_ns ? (s_awprot | 3'b010) : s_awprot)) e_prot = e_prot + 1;
        if (m_awstashlpiden !== (stash >= 0) || m_awstashlpid !== ((stash >= 0) ? stash[4:0] : 5'd0)) e_enc = e_enc + 1;
      end
      if (m_awatop !== 0 || m_awpbha !== 0 || m_awtagop !== 0 || m_awstashnid !== 0 || m_awstashniden !== 0) e_tie = e_tie + 1;
      if (remap && outid_w[m_awid] != 0) e_sid = e_sid + 1;
      outid_w[m_awid] = outid_w[m_awid] + 1;
      wa_q[wa_t % Q] = m_awaddr; wl_q[wa_t % Q] = m_awlen; wid_q[wa_t % Q] = m_awid; full_q[wa_t % Q] = (m_awsnoop[0] == 1'b1);
      wa_t = wa_t + 1; n_out_w = n_out_w + 1;
    end
    // ---- W beats (in AW order)
    if (m_wvalid && m_wready) begin
      if (m_wdata !== dat(wa_q[wa_h % Q], wbeat)) e_pass = e_pass + 1;
      if (m_wlast !== (wbeat == wl_q[wa_h % Q])) e_pass = e_pass + 1;
      if (full_q[wa_h % Q] && m_wstrb !== {BB{1'b1}}) n_strb = n_strb + 1;
      if (m_wtag !== 0 || m_wtagupdate !== 0) e_tie = e_tie + 1;
      if (m_wlast) begin
        slot = -1; for (k = 0; k < P; k = k + 1) if (!pw_v[k] && slot < 0) slot = k;
        pw_v[slot] = 1; pw_a[slot] = wa_q[wa_h % Q]; pw_id[slot] = wid_q[wa_h % Q];
        pw_due[slot] = cyc + 1 + {$random(seed)} % 24; pw_seq[slot] = seq; seq = seq + 1;
        wa_h = wa_h + 1; wbeat = 0;
      end else wbeat = wbeat + 1;
    end
    // ---- B
    if (m_bvalid && m_bready) begin
      m_bvalid <= 0;
      for (k = 0; k < P; k = k + 1) if (pw_v[k] && pw_id[k] == m_bid && pw_seq[k] == bseq) begin pw_v[k] = 0; end
      outid_w[m_bid] = outid_w[m_bid] - 1; n_out_w = n_out_w - 1;
    end
    if (!m_bvalid || (m_bvalid && m_bready)) begin
      sel = -1;
      for (k = 0; k < P; k = k + 1) if (pw_v[k] && cyc >= pw_due[k]) begin
        cand = 1;
        for (i = 0; i < P; i = i + 1) if (pw_v[i] && i != k && pw_id[i] == pw_id[k] && pw_seq[i] < pw_seq[k]) cand = 0;
        if (!ooo) for (i = 0; i < P; i = i + 1) if (pw_v[i] && i != k && pw_seq[i] < pw_seq[k]) cand = 0;
        if (cand && (sel < 0 || (ooo ? ($random(seed) & 1) : pw_seq[k] < pw_seq[sel]))) sel = k;
      end
      if (sel >= 0) begin
        m_bvalid <= 1; m_bid <= pw_id[sel]; m_bresp <= rsp(pw_a[sel], 8'd0); bseq = pw_seq[sel];
        pw_due[sel] = 32'h7fffffff;   // in flight, not selectable again
      end
    end
    // W ready only while an accepted AW still waits for data (decided after this edge's updates)
    m_wready  <= (wa_h < wa_t) && !(m_wvalid && m_wready && m_wlast && wa_h + 1 > wa_t) && (($random(seed) % 3) != 0);
    // ---- tie-offs every cycle
    if (m_syscoreq !== 0 || m_acready !== 0 || m_crvalid !== 0) e_tie = e_tie + 1;
  end
  // ---------------- VALID stability and AWAKEUP rules on the ACP side
  reg p_arv = 0, p_awv = 0, p_ar_wait = 0, p_aw_wait = 0, p_wake = 0; reg [AW-1:0] p_araddr, p_awaddr; reg [3:0] p_awsnoop;
  always @(posedge clk) if (rstn) begin
    if (p_ar_wait && (!m_arvalid || m_araddr !== p_araddr)) e_vld = e_vld + 1;
    if (p_aw_wait && (!m_awvalid || m_awaddr !== p_awaddr || m_awsnoop !== p_awsnoop)) e_vld = e_vld + 1;
    // S7 A14.1.1: AWAKEUP high in a cycle where AxVALID is high and AxREADY low -> stays high until AxREADY
    if ((p_ar_wait || p_aw_wait) && p_wake && !m_awakeup) e_wake = e_wake + 1;
    // adapter's claim (M36): high whenever an ACP transaction is outstanding (checked one cycle after the change)
    if ((n_out_r + n_out_w) > 1 && !m_awakeup) e_wake = e_wake + 1;
    p_ar_wait = m_arvalid && !m_arready; p_aw_wait = m_awvalid && !m_awready; p_wake = m_awakeup;
    p_araddr = m_araddr; p_awaddr = m_awaddr; p_awsnoop = m_awsnoop;
  end
  // ---------------- run
  integer done_cyc, fail;
  initial begin
    repeat (5) @(posedge clk); rstn = 1;
    wait (n_rdone == N && n_bdone == N) ; done_cyc = cyc;
    repeat (20) @(posedge clk);
    fail = (e_enc || e_prot || e_pass || e_tie || e_sid || e_vld || e_wake || (strb_strict && n_strb));
    $display("ADAPTER_UNIT remap=%0d reorder=%0d ooo=%0d stash=%0d N=%0d seed=%0d partial=%0d cycles=%0d", remap, reorder,
             ooo, stash, N, seed, partial, done_cyc);
    $display("ADAPTER_UNIT counts full=%0d ptl=%0d reads=%0d writes=%0d r_sent_out_of_order=%0d dut_err_order=%0d dut_n_ooo_r=%0d dut_n_ooo_w=%0d",
             n_full, n_ptl, n_rdone, n_bdone, n_ooo_sent, dut.err_order, dut.n_ooo_r, dut.n_ooo_w);
    $display("ADAPTER_UNIT errors rresp_only=%0d prot=%0d enc=%0d pass=%0d tie=%0d sid=%0d resp=%0d vld=%0d wake=%0d strb_full_partial=%0d",
             e_rresp, e_prot, e_enc, e_pass, e_tie, e_sid, e_resp, e_vld, e_wake, n_strb);
    if (expect_fail) $display("ADAPTER_UNIT %s (negative control: resp errors expected)", (e_resp > 0 && !fail) ? "PASS" : "FAIL");
    else $display("ADAPTER_UNIT %s", (!fail && e_resp == 0) ? "PASS" : "FAIL");
    $finish;
  end
  initial begin #(20000000); $display("ADAPTER_UNIT TIMEOUT rdone=%0d bdone=%0d", n_rdone, n_bdone); $finish; end
endmodule
