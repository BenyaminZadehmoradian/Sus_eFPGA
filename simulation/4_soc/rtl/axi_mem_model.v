// Behavioral AXI4 / ACE5-Lite subordinate memory for the stage-2 path simulation (report §7.3). Testbench only.
//
// Timing (one fixed latency per transaction, the same meaning as user_stall in stage 1, report §7.4):
//   read : AR handshake sampled at edge t  -> first R beat sampled at edge t + lat_r, next beats back to back
//   write: W handshake with WLAST at edge t -> B sampled at edge t + lat_w
//   lat_r, lat_w are cycles of clk (>= 1; 1 = no extra latency). AWREADY/ARREADY are high while the request
//   queue has room; WREADY is high while a write address is queued or is being accepted in the same cycle.
// Memory: WORDS words of DW bits starting at byte address BASE. Init from +<INIT_ARG>=<hex file> (one word per
// line, $readmemh). Out-of-range accesses are counted in err_range.
// Checks (counted, never silent):
//   ACP rules of the DSU-110 in 256-bit mode (report §3.1, S3 §10.3): AxLEN 0 or 1; AxADDR[5:0] = 0 when AxLEN != 0
//   partial WSTRB beats (H3)
//   CHECK_ACE=1: the ACE5-Lite request attributes of M8 (S7 Issue L, Table A7.3 / A7.4 / A4.4):
//     AR: ARSNOOP 0b0000 with ARDOMAIN Shareable (0b01) = ReadOnce, ARCACHE 0b1111
//     AW: AWSNOOP 0b0001 with AWDOMAIN 0b01 = WriteUniqueFull for cache line sized Regular writes, otherwise
//         0b0000 = WriteUniquePtl; AWCACHE 0b1111
// SAMEID_STALL=1 (the ACP instance): S3 §10.4 "The ACP master must avoid sending more than one outstanding transaction
//   on the same AXI ID to prevent the second transaction stalling the interface until the first has completed."
//   A request whose ID still has an outstanding transaction in the same direction is not accepted (AxREADY low) until
//   that transaction has completed (last R beat / B handshake). Counted in n_sameid_wait_ar / _aw (cycles).
//   Mode A never has two outstanding transactions on one ID, so this changes nothing there (report §7.3.5).
// Added 2026-10-20 (audit against S3 / S7, report §7.3.6); all off by default, every existing run is unchanged:
//   +WAKEUP=1 (study "wakeup", M36): the ACP side waits for AWAKEUP before accepting a request or write data
//     (S7 A14.1.1: "A Subordinate is permitted to wait for AWAKEUP to be asserted before asserting ARREADY,
//     AWREADY, or WREADY"). An AWAKEUP register set from AxVALID is high one edge after AxVALID, so the first
//     acceptance after an idle period costs one cycle of this clock.
//   +OOO=1 (study "mode_b_ooo", M38): responses to transactions with different IDs are returned out of issue order
//     (S7 A5.3: no ordering guarantee between "Transactions with different IDs"): among the requests whose latency has
//     elapsed the NEWEST is served first (LIFO, the most adverse order for a manager that expects issue order).
//     Same-ID order is kept by construction (SAMEID_STALL: one outstanding transaction per ID); OOO needs
//     SAMEID_STALL = 1 and is ignored otherwise (the direct-path models of chain 0 stay in order).
//   Tie-off checks (M37), counted in err_tieoff: at every AW / AR handshake AWATOP = 0, AxPBHA = 0, AxTAGOP = 0b00,
//     AWSTASHNIDEN = 0; at every W beat WTAGUPDATE = 0; SYSCOREQ must stay LOW (S3 §10.5) and the ACP never
//     drives the AC channel (SYSCOACK stays LOW, ACVALID 0). CRVALID from the manager is counted in err_tieoff too.
module axi_mem_model #(
  parameter IDW = 1,
  parameter AW = 64,
  parameter DW = 256,
  parameter WORDS = 1536,
  parameter [63:0] BASE = 64'h0000_0000_1000_0000,
  parameter CHECK_ACE = 0,
  parameter SAMEID_STALL = 0,
  parameter DEPTH = 64,
  parameter LINE_BYTES = 64,
  parameter INIT_ARG = "MEM_INIT"
)(
  input               clk,
  input               rstn,
  input  [31:0]       lat_r,
  input  [31:0]       lat_w,
  // write address
  input               awvalid,
  output              awready,
  input  [IDW-1:0]    awid,
  input  [AW-1:0]     awaddr,
  input  [7:0]        awlen,
  input  [2:0]        awsize,
  input  [1:0]        awburst,
  input  [3:0]        awcache,
  input  [3:0]        awsnoop,
  input  [1:0]        awdomain,
  input               awstashlpiden,
  input  [4:0]        awstashlpid,
  // write data
  input               wvalid,
  output              wready,
  input  [DW-1:0]     wdata,
  input  [DW/8-1:0]   wstrb,
  input               wlast,
  // write response
  output reg          bvalid,
  input               bready,
  output reg [IDW-1:0] bid,
  output [1:0]        bresp,
  // read address
  input               arvalid,
  output              arready,
  input  [IDW-1:0]    arid,
  input  [AW-1:0]     araddr,
  input  [7:0]        arlen,
  input  [2:0]        arsize,
  input  [1:0]        arburst,
  input  [3:0]        arcache,
  input  [3:0]        arsnoop,
  input  [1:0]        ardomain,
  // read data
  output reg          rvalid,
  input               rready,
  output reg [IDW-1:0] rid,
  output reg [DW-1:0] rdata,
  output reg          rlast,
  output [1:0]        rresp,
  // ---- added 2026-10-20 (report §7.3.6): wake-up, Coherency Connection / DVM channels, tie-off checks
  input               awakeup,
  input               syscoreq,
  output              syscoack,
  output              acvalid,
  input               acready,
  output [AW-1:0]     acaddr,
  output [3:0]        acvmidext,
  output              acwakeup,
  input               crvalid,
  output              crready,
  input  [5:0]        awatop,
  input  [3:0]        awpbha,
  input  [3:0]        arpbha,
  input  [1:0]        awtagop,
  input  [1:0]        artagop,
  input  [(DW+127)/128*4-1:0] wtag,
  input  [(DW+127)/128-1:0]   wtagupdate,
  output [(DW+127)/128*4-1:0] rtag,
  input  [10:0]       awstashnid,
  input               awstashniden
);
  assign syscoack = 1'b0; assign acvalid = 1'b0; assign acaddr = {AW{1'b0}}; assign acvmidext = 4'd0;
  assign acwakeup = 1'b0; assign crready = 1'b1; assign rtag = {((DW+127)/128*4){1'b0}};
  integer wakeup_arg, ooo_arg; reg wait_wakeup, ooo;
  initial begin
    if (!$value$plusargs("WAKEUP=%d", wakeup_arg)) wakeup_arg = 0;
    if (!$value$plusargs("OOO=%d", ooo_arg)) ooo_arg = 0;
    wait_wakeup = (wakeup_arg != 0); ooo = (ooo_arg != 0) && (SAMEID_STALL != 0);
  end
  localparam BB = DW / 8;                 // bytes per beat

  reg [DW-1:0] mem [0:WORDS-1];
  reg [8*512-1:0] init_file;
  integer i;
  initial begin
    for (i = 0; i < WORDS; i = i + 1) mem[i] = {DW{1'b0}};
    if ($value$plusargs({INIT_ARG, "=%s"}, init_file)) $readmemh(init_file, mem);
  end

  assign bresp = 2'b00;
  assign rresp = 2'b00;

  // statistics and checks (read by the testbench at the end)
  integer n_ar, n_aw, n_r, n_w, n_b, err_range, err_acp, err_ace, n_ptl_strb, err_wlast, n_stash;
  integer err_tieoff, n_wakeup_wait, n_ooo_served;
  // access pattern of the master (owner 2026-10-21: measure, do not assume, which scenarios occur): per 64-byte line,
  // was it read / written before? n_reread = a read of a line read before (Sniper model: the core's copy is Shared
  // after the first ACP read -> scenario R-S, report §5, H1); n_rd_after_wr = a read of a line this run wrote;
  // n_wr_after_rd = a write to a line this run read (in-place / overlap -> W-*-S, H2); n_rewrite = a write to a line
  // written before; lines_rd / lines_wr = distinct lines; partial strobes are n_ptl_strb (W-ptl, H3).
  integer n_reread, n_rd_after_wr, n_wr_after_rd, n_rewrite, lines_rd, lines_wr;
  reg [1:0] lseen [0:(WORDS+1)/2];       // bit 0 read, bit 1 written; index = word index / 2 (64-byte line)
  reg [63:0] ln_;
  integer n_sameid_wait_ar, n_sameid_wait_aw, max_out_r, max_out_w, out_r, out_w;
  // outstanding transactions per ID (same-ID rule); the busy masks seen by the ready outputs are registers
  localparam NIDS = 1 << IDW;
  integer rd_cnt [0:NIDS-1];
  integer wr_cnt [0:NIDS-1];
  reg [NIDS-1:0] rbusy_r, wbusy_r;
  integer q;
  // stash mode (study "stash", M33): +STASH_LPID=<core> makes every write a stash into that core's L2; -1 = off
  integer stash_lpid; reg stash_mode;
  initial begin
    if (!$value$plusargs("STASH_LPID=%d", stash_lpid)) stash_lpid = -1;
    stash_mode = (stash_lpid >= 0);
  end
  reg [63:0] cyc;

  // ---------------- read side
  reg [AW-1:0]  rq_addr [0:DEPTH-1];
  reg [7:0]     rq_len  [0:DEPTH-1];
  reg [IDW-1:0] rq_id   [0:DEPTH-1];
  reg [63:0]    rq_due  [0:DEPTH-1];
  reg           rq_v    [0:DEPTH-1];     // slot holds a request (OOO removes slots from the middle)
  integer rq_h, rq_t, rq_n, rq_p, bq_p, rq_sel, bq_sel, sel_i;   // rq_p / bq_p: ring positions in use (valid + freed-in-the-middle)
  reg          r_act;
  reg [AW-1:0] r_addr;
  reg [7:0]    r_len, r_beat;
  // Ready outputs come from registers updated with non-blocking assignments (ready_upd below), not straight from
  // the blocking queue counters: a counter changed inside this clocked block would change arready/awready/wready
  // in the same time step, and a manager whose clock arrives a few delta cycles later (the SmartConnect block
  // design: its clock passes through continuous assignments) would sample the post-edge value. Owner's run
  // 2026-10-15 (stage acp_sc): the SmartConnect saw WREADY low after an accepted WLAST beat, kept the beat, and
  // the memory saw 99 W beats for 66 AW (33 WLAST errors) and the run hung. Same values as before at every edge.
  reg ar_ok_r, aw_ok_r, wq_nz_r;
  // wait_wakeup: the ready outputs are gated by AWAKEUP (S7 A14.1.1). AWAKEUP is a register of the manager (S7 A14.1:
  // glitch-free, "generated directly from a register"), so the gated ready still changes only right after the edge
  // (the registered-ready rule above). awakeup_r (the sampled value) only serves the n_wakeup_wait statistic.
  reg awakeup_r;
  wire wake_ok = !wait_wakeup || awakeup;
  assign arready = ar_ok_r && !(SAMEID_STALL && rbusy_r[arid]) && wake_ok;

  // ---------------- write side
  reg [AW-1:0]  wq_addr [0:DEPTH-1];
  reg [7:0]     wq_len  [0:DEPTH-1];
  reg           wq_full [0:DEPTH-1];     // WriteUniqueFull(Stash): every W strobe must be set (S7 A8.5.1)
  reg [IDW-1:0] wq_id   [0:DEPTH-1];
  integer wq_h, wq_t, wq_n;
  reg [7:0] w_beat;
  reg [IDW-1:0] bq_id  [0:DEPTH-1];
  reg [63:0]    bq_due [0:DEPTH-1];
  reg           bq_v   [0:DEPTH-1];
  integer bq_h, bq_t, bq_n;
  assign awready = aw_ok_r && !(SAMEID_STALL && wbusy_r[awid]) && wake_ok;
  assign wready  = (wq_nz_r || (awvalid && awready)) && wake_ok;

  function [63:0] widx;                  // word index of a byte address, or WORDS when out of range
    input [AW-1:0] a;
    reg [AW-1:0] off;
    begin
      off = a - BASE;
      if (a < BASE || (off / BB) >= WORDS) widx = WORDS;
      else widx = off / BB;
    end
  endfunction

  function regular_line;                 // cache line sized and Regular (S7 A3.1.8, A7.2): one 64-byte line
    input [AW-1:0] a; input [7:0] len; input [2:0] size; input [1:0] burst;
    begin
      regular_line = ((len + 1) * (1 << size) == LINE_BYTES) && ((1 << size) == BB) && (burst == 2'b01)
                     && (a % LINE_BYTES == 0);
    end
  endfunction

  function [63:0] lat_or_1; input [31:0] l; begin lat_or_1 = (l == 0) ? 1 : l; end endfunction

  reg [63:0] k;
  reg [DW-1:0] tmp;
  reg rv, bv;
  integer b;
  always @(posedge clk) begin
    if (!rstn) begin
      cyc <= 0; rvalid <= 1'b0; rlast <= 1'b0; rid <= {IDW{1'b0}}; rdata <= {DW{1'b0}};
      bvalid <= 1'b0; bid <= {IDW{1'b0}};
      rq_h = 0; rq_t = 0; rq_n = 0; r_act = 1'b0; r_beat = 0;
      wq_h = 0; wq_t = 0; wq_n = 0; w_beat = 0; bq_h = 0; bq_t = 0; bq_n = 0;
      n_ar = 0; n_aw = 0; n_r = 0; n_w = 0; n_b = 0; err_range = 0; err_acp = 0; err_ace = 0;
      n_ptl_strb = 0; err_wlast = 0; n_stash = 0; err_tieoff = 0; n_wakeup_wait = 0; n_ooo_served = 0;
      n_reread = 0; n_rd_after_wr = 0; n_wr_after_rd = 0; n_rewrite = 0; lines_rd = 0; lines_wr = 0;
      for (ln_ = 0; ln_ <= (WORDS + 1) / 2; ln_ = ln_ + 1) lseen[ln_] = 2'b00;
      for (q = 0; q < DEPTH; q = q + 1) begin rq_v[q] = 1'b0; bq_v[q] = 1'b0; end
      rq_p = 0; bq_p = 0;
      awakeup_r <= 1'b0;
      n_sameid_wait_ar = 0; n_sameid_wait_aw = 0; max_out_r = 0; max_out_w = 0; out_r = 0; out_w = 0;
      for (q = 0; q < NIDS; q = q + 1) begin rd_cnt[q] = 0; wr_cnt[q] = 0; end
      rbusy_r <= {NIDS{1'b0}}; wbusy_r <= {NIDS{1'b0}};
      ar_ok_r <= 1'b1; aw_ok_r <= 1'b1; wq_nz_r <= 1'b0;
    end else begin
      cyc <= cyc + 1;
      awakeup_r <= awakeup;
      if (syscoreq || crvalid) err_tieoff = err_tieoff + 1;
      if (wait_wakeup && !awakeup && (arvalid || awvalid || wvalid)) n_wakeup_wait = n_wakeup_wait + 1;
      if (SAMEID_STALL && arvalid && ar_ok_r && rbusy_r[arid]) n_sameid_wait_ar = n_sameid_wait_ar + 1;
      if (SAMEID_STALL && awvalid && aw_ok_r && wbusy_r[awid]) n_sameid_wait_aw = n_sameid_wait_aw + 1;
      // ======== read address
      if (arvalid && arready) begin
        n_ar = n_ar + 1;
        if (arlen > 1 || (arlen != 0 && araddr[5:0] != 6'd0)) err_acp = err_acp + 1;
        if (CHECK_ACE && !(arsnoop == 4'b0000 && ardomain == 2'b01 && arcache == 4'b1111)) err_ace = err_ace + 1;
        if (CHECK_ACE && !(arpbha == 4'd0 && artagop == 2'b00)) err_tieoff = err_tieoff + 1;
        ln_ = widx(araddr) / 2;
        if (ln_ <= (WORDS + 1) / 2) begin
          if (lseen[ln_][0]) n_reread = n_reread + 1; else lines_rd = lines_rd + 1;
          if (lseen[ln_][1]) n_rd_after_wr = n_rd_after_wr + 1;
          lseen[ln_][0] = 1'b1;
        end
        rq_addr[rq_t] = araddr; rq_len[rq_t] = arlen; rq_id[rq_t] = arid; rq_v[rq_t] = 1'b1;
        rq_due[rq_t] = cyc + lat_or_1(lat_r) - 1;       // presented at this edge -> sampled lat_r edges later
        rd_cnt[arid] = rd_cnt[arid] + 1; out_r = out_r + 1; if (out_r > max_out_r) max_out_r = out_r;
        rq_t = (rq_t + 1) % DEPTH; rq_n = rq_n + 1; rq_p = rq_p + 1;
      end
      // ======== read data
      rv = rvalid;
      if (rvalid && rready) begin
        n_r = n_r + 1;
        if (rlast) begin r_act = 1'b0; rv = 1'b0; rd_cnt[rid] = rd_cnt[rid] - 1; out_r = out_r - 1; end
        else begin
          r_beat = r_beat + 1;
          k = widx(r_addr + r_beat * BB);
          if (k == WORDS) begin err_range = err_range + 1; rdata <= {DW{1'b0}}; end else rdata <= mem[k];
          rlast <= (r_beat == r_len);
        end
      end
      // next read to serve: the head (issue order), or with OOO the newest request whose latency has elapsed
      rq_sel = -1;
      if (!r_act && rq_n != 0) begin
        if (!ooo) begin if (cyc >= rq_due[rq_h]) rq_sel = rq_h; end
        else for (sel_i = 0; sel_i < DEPTH; sel_i = sel_i + 1)
          if (rq_v[(rq_h + sel_i) % DEPTH] && cyc >= rq_due[(rq_h + sel_i) % DEPTH]) rq_sel = (rq_h + sel_i) % DEPTH;
      end
      if (rq_sel >= 0) begin
        if (rq_sel != rq_h) n_ooo_served = n_ooo_served + 1;
        r_addr = rq_addr[rq_sel]; r_len = rq_len[rq_sel]; r_beat = 0; r_act = 1'b1;
        rid <= rq_id[rq_sel];
        k = widx(r_addr);
        if (k == WORDS) begin err_range = err_range + 1; rdata <= {DW{1'b0}}; end else rdata <= mem[k];
        rlast <= (r_len == 0);
        rv = 1'b1;
        rq_v[rq_sel] = 1'b0; rq_n = rq_n - 1;
        while (rq_p != 0 && !rq_v[rq_h]) begin rq_h = (rq_h + 1) % DEPTH; rq_p = rq_p - 1; end   // skip freed slots
      end
      rvalid <= rv;
      // ======== write address (queued first, so a W beat in the same cycle finds it)
      if (awvalid && awready) begin
        n_aw = n_aw + 1;
        if (awlen > 1 || (awlen != 0 && awaddr[5:0] != 6'd0)) err_acp = err_acp + 1;
        if (CHECK_ACE && !(awdomain == 2'b01 && awcache == 4'b1111 &&
                           awsnoop == (stash_mode ? (regular_line(awaddr, awlen, awsize, awburst) ? 4'b1001 : 4'b1000)
                                                  : (regular_line(awaddr, awlen, awsize, awburst) ? 4'b0001 : 4'b0000)) &&
                           awstashlpiden == stash_mode && awstashlpid == (stash_mode ? stash_lpid[4:0] : 5'd0)))
          err_ace = err_ace + 1;
        if (awstashlpiden) n_stash = n_stash + 1;
        if (CHECK_ACE && !(awatop == 6'd0 && awpbha == 4'd0 && awtagop == 2'b00 && awstashniden == 1'b0 &&
                           awstashnid == 11'd0)) err_tieoff = err_tieoff + 1;
        ln_ = widx(awaddr) / 2;
        if (ln_ <= (WORDS + 1) / 2) begin
          if (lseen[ln_][1]) n_rewrite = n_rewrite + 1; else lines_wr = lines_wr + 1;
          if (lseen[ln_][0]) n_wr_after_rd = n_wr_after_rd + 1;
          lseen[ln_][1] = 1'b1;
        end
        wq_addr[wq_t] = awaddr; wq_len[wq_t] = awlen; wq_id[wq_t] = awid;
        wq_full[wq_t] = (awsnoop == 4'b0001 || awsnoop == 4'b1001);
        wr_cnt[awid] = wr_cnt[awid] + 1; out_w = out_w + 1; if (out_w > max_out_w) max_out_w = out_w;
        wq_t = (wq_t + 1) % DEPTH; wq_n = wq_n + 1;
      end
      // ======== write data
      if (wvalid && wready) begin
        n_w = n_w + 1;
        if (wstrb != {BB{1'b1}}) n_ptl_strb = n_ptl_strb + 1;
        // S7 A8.5.1 "For write transactions all write strobes must be asserted"; S3 Table 10-6 (2026-10-21)
        if (CHECK_ACE && wq_full[wq_h] && wstrb != {BB{1'b1}}) err_ace = err_ace + 1;
        if (CHECK_ACE && (wtagupdate != 0 || wtag != 0)) err_tieoff = err_tieoff + 1;
        k = widx(wq_addr[wq_h] + w_beat * BB);
        if (k == WORDS) err_range = err_range + 1;
        else begin
          tmp = mem[k];
          for (b = 0; b < BB; b = b + 1) if (wstrb[b]) tmp[8*b +: 8] = wdata[8*b +: 8];
          mem[k] = tmp;
        end
        if (wlast) begin
          if (w_beat != wq_len[wq_h]) err_wlast = err_wlast + 1;
          bq_id[bq_t] = wq_id[wq_h]; bq_due[bq_t] = cyc + lat_or_1(lat_w) - 1; bq_v[bq_t] = 1'b1;
          bq_t = (bq_t + 1) % DEPTH; bq_n = bq_n + 1; bq_p = bq_p + 1;
          if (bq_p > DEPTH) err_range = err_range + 1;   // response queue overflow (never with <= DEPTH outstanding)
          wq_h = (wq_h + 1) % DEPTH; wq_n = wq_n - 1; w_beat = 0;
        end else begin
          if (w_beat == wq_len[wq_h]) err_wlast = err_wlast + 1;
          w_beat = w_beat + 1;
        end
      end
      // ======== write response
      bv = bvalid;
      if (bvalid && bready) begin n_b = n_b + 1; bv = 1'b0; wr_cnt[bid] = wr_cnt[bid] - 1; out_w = out_w - 1; end
      bq_sel = -1;
      if (!bv && bq_n != 0) begin
        if (!ooo) begin if (cyc >= bq_due[bq_h]) bq_sel = bq_h; end
        else for (sel_i = 0; sel_i < DEPTH; sel_i = sel_i + 1)
          if (bq_v[(bq_h + sel_i) % DEPTH] && cyc >= bq_due[(bq_h + sel_i) % DEPTH]) bq_sel = (bq_h + sel_i) % DEPTH;
      end
      if (bq_sel >= 0) begin
        if (bq_sel != bq_h) n_ooo_served = n_ooo_served + 1;
        bid <= bq_id[bq_sel]; bv = 1'b1;
        bq_v[bq_sel] = 1'b0; bq_n = bq_n - 1;
        while (bq_p != 0 && !bq_v[bq_h]) begin bq_h = (bq_h + 1) % DEPTH; bq_p = bq_p - 1; end
      end
      bvalid <= bv;
      // ======== ready_upd: the queue state after this edge, visible to the managers only from the next edge
      ar_ok_r <= (rq_p < DEPTH); aw_ok_r <= (wq_n < DEPTH); wq_nz_r <= (wq_n != 0);
      for (q = 0; q < NIDS; q = q + 1) begin rbusy_r[q] <= (rd_cnt[q] != 0); wbusy_r[q] <= (wr_cnt[q] != 0); end
    end
  end
endmodule
