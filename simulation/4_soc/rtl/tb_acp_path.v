`timescale 1ps / 1ps
// Stage-2 testbench (report §7.3): the HLS RTL with the FPGA-side path to the ACP.
//
//   +CHAIN=0  direct path: each m_axi bundle -> its own memory model on ap_clk (the stage-1 situation; used to check
//             that this testbench reproduces the stage-1 cosim cycle counts)
//   EFPGA_NO_CDC (compile define, flow/acp/path_split.sh): chain 1 without the clock converter, adapter + ACP memory
//             model on ap_clk (measurement of the cycles of each block; default builds unchanged)
//   +CHAIN=1  IP path: gmem_rd (S00), gmem_wr (S01) -> AXI Crossbar 2:1 -> AXI Clock Converter (asynchronous,
//             ap_clk -> dsu_clk) -> ACE5-Lite adapter -> one memory model on dsu_clk (ACP side)
//   The memory model applies the scenario latency in its own clock cycles:
//     cycles = ceil(LAT_R_PS / period) (>= 1), the same rule as model/latency_model.py for stage 1 at 100 MHz.
//
// Plusargs: CHAIN, LAT_R_PS, LAT_W_PS (ps, 0 = no extra latency), AP_PERIOD_PS (10000), DSU_PERIOD_PS (500 = 2 GHz,
//   M7), DSU_PHASE_PS (0), BASE (hex, 10000000), BUF_BYTES (16384; argument i at BASE + i x BUF_BYTES), MEM_INIT (hex words, read by the memory models),
//   OUT (hex words of the last pointer argument, written at the end), VCD (port trace), TAIL_CYCLES (200),
//   ID_REMAP (0; 1 = adapter gives every outstanding transaction its own ACP ID, study mode_b, report §7.3.5),
//   REORDER (0; 1 = the adapter's reorder buffer, needs ID_REMAP=1; study mode_b_ooo, report §7.3.6, M38),
//   WAKEUP (0; 1 = the ACP waits for AWAKEUP, study wakeup, M36) and OOO (0; 1 = the ACP answers out of issue
//   order, M38) are read by axi_mem_model.v, TIMEOUT_NS (20000000).
// Generated includes (flow/acp/gen_glue.py): dut_glue.vh, dut_regs.vh, chain_glue.vh (whole_glue.vh with EFPGA_WHOLE).
module tb_acp_path;
  // memory model size: ACP_MEM_WORDS (32-byte words) from the generated dut_regs.vh (N_ARGS x BUF_BYTES / 32)
  reg ap_clk = 1'b0, dsu_clk = 1'b0, ap_rst_n = 1'b0, dsu_rst_n = 1'b0;
  reg chain = 1'b0;
  integer ap_ps, dsu_ps, dsu_phase, lat_r_ps, lat_w_ps, tail, ci, timeout_ns, buf_bytes;
  reg [63:0] base;
  reg [31:0] lat_r_ap, lat_w_ap, lat_r_dsu, lat_w_dsu;
  reg [8*512-1:0] out_file, vcd_file;

`ifdef EFPGA_WHOLE
  // whole-path power (flow/acp/path_power.sh PP_WHOLE=1, owner 2026-10-25): routed netlists in place of the RTL:
  // accelerator + crossbar (FPGA part, flow/power/path_timing.tcl), clock converter and adapter (flow/power/
  // side_impl.tcl, processor side in a real SoC); chain 1 only
  `include "whole_glue.vh"
  `include "dut_regs.vh"
`else
  `include "dut_glue.vh"
  `include "dut_regs.vh"
  `include "chain_glue.vh"
`endif
`ifdef EFPGA_CTRL_PATH
  // study ctrl_path (owner 2026-11-30, report 15.94, M77): the CPU's register writes / status reads cross an AMD AXI
  // Clock Converter (AXI4-Lite, async, dsu_clk -> ap_clk) to the accelerator's AXI-Lite port (gen_glue.py ctl)
  `include "ctl_glue.vh"
`endif

`ifdef EFPGA_NETLIST
  // routed netlist of the accelerator (study path_power, flow/acp/path_power.sh): its internal ap_start / ap_done nets
  // do not exist; the phase windows of a netlist run come from the RTL run of the same case
  wire ap_start = 1'b0;
  wire ap_done  = 1'b0;
`else
  wire ap_start = dut.ap_start;      // internal nets read by flow/analysis/vcd_axi_timing.py
  wire ap_done  = dut.ap_done;
`endif

`ifdef EFPGA_NO_CDC
  // measurement build (flow/acp/path_split.sh, owner 2026-11-03): no clock converter, so the adapter and the ACP
  // memory model run on ap_clk; the latency is then counted in ap_clk cycles, as in chain 0
`ifdef EFPGA_WHOLE
  initial begin $display("EFPGA_ACP_ERROR EFPGA_NO_CDC cannot be combined with EFPGA_WHOLE"); $finish; end
`endif
  `define ACP_CLK ap_clk
  `define ACP_RSTN ap_rst_n
`else
  `define ACP_CLK dsu_clk
  `define ACP_RSTN dsu_rst_n
`endif

  function [31:0] cycles;            // ceil(ps / period), at least 1
    input integer ps; input integer period;
    begin cycles = (ps <= 0) ? 1 : (ps + period - 1) / period; if (cycles == 0) cycles = 1; end
  endfunction

  // ---------------- clocks
  initial begin
    if (!$value$plusargs("AP_PERIOD_PS=%d", ap_ps)) ap_ps = 10000;
    if (!$value$plusargs("DSU_PERIOD_PS=%d", dsu_ps)) dsu_ps = 500;
    if (!$value$plusargs("DSU_PHASE_PS=%d", dsu_phase)) dsu_phase = 0;
    if (ap_ps % 2 || dsu_ps % 2) begin $display("EFPGA_ACP_ERROR clock periods must be even (ps)"); $finish; end
  end
  initial begin #1; forever #(ap_ps / 2) ap_clk = ~ap_clk; end
  initial begin #1; #(dsu_phase); forever #(dsu_ps / 2) dsu_clk = ~dsu_clk; end

  // ---------------- memory models
  // addresses widened to the models' 64 bits by assignment (zero extension): with HLS -m_axi_addr64=false (study ifc_a32,
  // M57) the accelerator drives 32-bit addresses; with the default 64-bit ones this is a plain copy
  wire [63:0] d_rd_awaddr64 = d_gmem_rd_AWADDR, d_rd_araddr64 = d_gmem_rd_ARADDR;
  wire [63:0] d_wr_awaddr64 = d_gmem_wr_AWADDR, d_wr_araddr64 = d_gmem_wr_ARADDR;
  axi_mem_model #(.IDW(DUT_IDW), .CHECK_ACE(0), .WORDS(ACP_MEM_WORDS)) u_mem_rd (
    .clk(ap_clk), .rstn(ap_rst_n), .lat_r(lat_r_ap), .lat_w(lat_w_ap),
    .awvalid(d_gmem_rd_AWVALID), .awready(d_gmem_rd_AWREADY), .awid(d_gmem_rd_AWID), .awaddr(d_rd_awaddr64),
    .awlen(d_gmem_rd_AWLEN), .awsize(d_gmem_rd_AWSIZE), .awburst(d_gmem_rd_AWBURST), .awcache(d_gmem_rd_AWCACHE),
    .awsnoop(4'b0), .awdomain(2'b0), .awstashlpiden(1'b0), .awstashlpid(5'd0),
    .wvalid(d_gmem_rd_WVALID), .wready(d_gmem_rd_WREADY), .wdata(d_gmem_rd_WDATA), .wstrb(d_gmem_rd_WSTRB),
    .wlast(d_gmem_rd_WLAST),
    .bvalid(d_gmem_rd_BVALID), .bready(d_gmem_rd_BREADY), .bid(d_gmem_rd_BID), .bresp(d_gmem_rd_BRESP),
    .arvalid(d_gmem_rd_ARVALID), .arready(d_gmem_rd_ARREADY), .arid(d_gmem_rd_ARID), .araddr(d_rd_araddr64),
    .arlen(d_gmem_rd_ARLEN), .arsize(d_gmem_rd_ARSIZE), .arburst(d_gmem_rd_ARBURST), .arcache(d_gmem_rd_ARCACHE),
    .arsnoop(4'b0), .ardomain(2'b0),
    .rvalid(d_gmem_rd_RVALID), .rready(d_gmem_rd_RREADY), .rid(d_gmem_rd_RID), .rdata(d_gmem_rd_RDATA),
    .rlast(d_gmem_rd_RLAST), .rresp(d_gmem_rd_RRESP),
    .awakeup(1'b1), .syscoreq(1'b0), .acready(1'b0), .crvalid(1'b0), .awatop(6'd0), .awpbha(4'd0), .arpbha(4'd0),
    .awtagop(2'b00), .artagop(2'b00), .wtag(8'd0), .wtagupdate(2'd0), .awstashnid(11'd0), .awstashniden(1'b0),
    .syscoack(), .acvalid(), .acaddr(), .acvmidext(), .acwakeup(), .crready(), .rtag());
  axi_mem_model #(.IDW(DUT_IDW), .CHECK_ACE(0), .WORDS(ACP_MEM_WORDS)) u_mem_wr (
    .clk(ap_clk), .rstn(ap_rst_n), .lat_r(lat_r_ap), .lat_w(lat_w_ap),
    .awvalid(d_gmem_wr_AWVALID), .awready(d_gmem_wr_AWREADY), .awid(d_gmem_wr_AWID), .awaddr(d_wr_awaddr64),
    .awlen(d_gmem_wr_AWLEN), .awsize(d_gmem_wr_AWSIZE), .awburst(d_gmem_wr_AWBURST), .awcache(d_gmem_wr_AWCACHE),
    .awsnoop(4'b0), .awdomain(2'b0), .awstashlpiden(1'b0), .awstashlpid(5'd0),
    .wvalid(d_gmem_wr_WVALID), .wready(d_gmem_wr_WREADY), .wdata(d_gmem_wr_WDATA), .wstrb(d_gmem_wr_WSTRB),
    .wlast(d_gmem_wr_WLAST),
    .bvalid(d_gmem_wr_BVALID), .bready(d_gmem_wr_BREADY), .bid(d_gmem_wr_BID), .bresp(d_gmem_wr_BRESP),
    .arvalid(d_gmem_wr_ARVALID), .arready(d_gmem_wr_ARREADY), .arid(d_gmem_wr_ARID), .araddr(d_wr_araddr64),
    .arlen(d_gmem_wr_ARLEN), .arsize(d_gmem_wr_ARSIZE), .arburst(d_gmem_wr_ARBURST), .arcache(d_gmem_wr_ARCACHE),
    .arsnoop(4'b0), .ardomain(2'b0),
    .rvalid(d_gmem_wr_RVALID), .rready(d_gmem_wr_RREADY), .rid(d_gmem_wr_RID), .rdata(d_gmem_wr_RDATA),
    .rlast(d_gmem_wr_RLAST), .rresp(d_gmem_wr_RRESP),
    .awakeup(1'b1), .syscoreq(1'b0), .acready(1'b0), .crvalid(1'b0), .awatop(6'd0), .awpbha(4'd0), .arpbha(4'd0),
    .awtagop(2'b00), .artagop(2'b00), .wtag(8'd0), .wtagupdate(2'd0), .awstashnid(11'd0), .awstashniden(1'b0),
    .syscoack(), .acvalid(), .acaddr(), .acvmidext(), .acwakeup(), .crready(), .rtag());

  // ACE5-Lite side: adapter + memory model on dsu_clk (the ACP)
  // ACP-side ID width: at least 5 bits for the 32 IDs per direction of the adapter's ID remap (report §7.3.5, M34)
  localparam ACP_IDW = (CHAIN_IDW > 5) ? CHAIN_IDW : 5;
  wire [ACP_IDW-1:0] a_awid, a_bid, a_arid, a_rid;
  integer id_remap_arg, reorder_arg; reg id_remap, reorder;
  initial begin
    if (!$value$plusargs("ID_REMAP=%d", id_remap_arg)) id_remap_arg = 0;
    if (!$value$plusargs("REORDER=%d", reorder_arg)) reorder_arg = 0;
    id_remap = (id_remap_arg != 0); reorder = (reorder_arg != 0);
    if (reorder && !id_remap) begin $display("EFPGA_ACP_ERROR REORDER=1 needs ID_REMAP=1"); $finish; end
  end
  // added 2026-10-20 (report §7.3.6): wake-up, Coherency Connection / DVM channels, tie-offs between adapter and ACP
  wire a_awakeup, a_syscoreq, a_syscoack, a_acvalid, a_acready, a_acwakeup, a_crvalid, a_crready, a_awstashniden;
  wire [63:0] a_acaddr; wire [3:0] a_acvmidext, a_awpbha, a_arpbha; wire [5:0] a_awatop; wire [1:0] a_awtagop, a_artagop;
  wire [7:0] a_wtag, a_rtag; wire [1:0] a_wtagupdate; wire [10:0] a_awstashnid;
  wire [63:0] a_awaddr, a_araddr; wire [7:0] a_awlen, a_arlen; wire [2:0] a_awsize, a_arsize, a_awprot, a_arprot;
  wire [1:0] a_awburst, a_arburst, a_bresp, a_rresp, a_awdomain, a_ardomain;
  wire [0:0] a_awlock, a_arlock; wire [3:0] a_awcache, a_arcache, a_awqos, a_arqos, a_awsnoop, a_arsnoop;
  wire a_awvalid, a_awready, a_wlast, a_wvalid, a_wready, a_bvalid, a_bready, a_arvalid, a_arready;
  wire a_rlast, a_rvalid, a_rready, a_awstashlpiden; wire [4:0] a_awstashlpid;
  // stash mode (study "stash", M33): +STASH_LPID=<core instance> (-1 / absent = off)
  integer stash_lpid_arg; reg stash_en; reg [4:0] stash_lpid;
  initial begin
    if (!$value$plusargs("STASH_LPID=%d", stash_lpid_arg)) stash_lpid_arg = -1;
    stash_en = (stash_lpid_arg >= 0); stash_lpid = stash_en ? stash_lpid_arg[4:0] : 5'd0;
  end
  wire [255:0] a_wdata, a_rdata; wire [31:0] a_wstrb;
`ifdef EFPGA_WHOLE
  // routed netlist of the adapter (flow/power/side_impl.tcl, the same parameters as generics): no parameter override
  ace5lite_adapter u_adapter (
`else
  ace5lite_adapter #(.IDW(CHAIN_IDW), .MIDW(ACP_IDW), .NID(32)) u_adapter (
`endif
    .clk(`ACP_CLK), .rstn(`ACP_RSTN), .id_remap(id_remap), .reorder(reorder),
    .m_awakeup(a_awakeup), .m_syscoreq(a_syscoreq), .m_syscoack(a_syscoack),
    .m_acvalid(a_acvalid), .m_acready(a_acready), .m_acaddr(a_acaddr), .m_acvmidext(a_acvmidext), .m_acwakeup(a_acwakeup),
    .m_crvalid(a_crvalid), .m_crready(a_crready), .m_awatop(a_awatop), .m_awpbha(a_awpbha), .m_arpbha(a_arpbha),
    .m_awtagop(a_awtagop), .m_artagop(a_artagop), .m_wtag(a_wtag), .m_wtagupdate(a_wtagupdate), .m_rtag(a_rtag),
    .m_awstashnid(a_awstashnid), .m_awstashniden(a_awstashniden),
    .stash_en(stash_en), .stash_lpid(stash_lpid), .m_awstashlpiden(a_awstashlpiden), .m_awstashlpid(a_awstashlpid),
    .s_awid(cm_awid), .s_awaddr(cm_awaddr), .s_awlen(cm_awlen), .s_awsize(cm_awsize), .s_awburst(cm_awburst),
    .s_awlock(cm_awlock), .s_awcache(cm_awcache), .s_awprot(cm_awprot), .s_awqos(cm_awqos),
    .s_awvalid(cm_awvalid), .s_awready(cm_awready),
    .s_wdata(cm_wdata), .s_wstrb(cm_wstrb), .s_wlast(cm_wlast), .s_wvalid(cm_wvalid), .s_wready(cm_wready),
    .s_bid(cm_bid), .s_bresp(cm_bresp), .s_bvalid(cm_bvalid), .s_bready(cm_bready),
    .s_arid(cm_arid), .s_araddr(cm_araddr), .s_arlen(cm_arlen), .s_arsize(cm_arsize), .s_arburst(cm_arburst),
    .s_arlock(cm_arlock), .s_arcache(cm_arcache), .s_arprot(cm_arprot), .s_arqos(cm_arqos),
    .s_arvalid(cm_arvalid), .s_arready(cm_arready),
    .s_rid(cm_rid), .s_rdata(cm_rdata), .s_rresp(cm_rresp), .s_rlast(cm_rlast), .s_rvalid(cm_rvalid),
    .s_rready(cm_rready),
    .m_awid(a_awid), .m_awaddr(a_awaddr), .m_awlen(a_awlen), .m_awsize(a_awsize), .m_awburst(a_awburst),
    .m_awlock(a_awlock), .m_awcache(a_awcache), .m_awprot(a_awprot), .m_awqos(a_awqos), .m_awsnoop(a_awsnoop),
    .m_awdomain(a_awdomain), .m_awvalid(a_awvalid), .m_awready(a_awready),
    .m_wdata(a_wdata), .m_wstrb(a_wstrb), .m_wlast(a_wlast), .m_wvalid(a_wvalid), .m_wready(a_wready),
    .m_bid(a_bid), .m_bresp(a_bresp), .m_bvalid(a_bvalid), .m_bready(a_bready),
    .m_arid(a_arid), .m_araddr(a_araddr), .m_arlen(a_arlen), .m_arsize(a_arsize), .m_arburst(a_arburst),
    .m_arlock(a_arlock), .m_arcache(a_arcache), .m_arprot(a_arprot), .m_arqos(a_arqos), .m_arsnoop(a_arsnoop),
    .m_ardomain(a_ardomain), .m_arvalid(a_arvalid), .m_arready(a_arready),
    .m_rid(a_rid), .m_rdata(a_rdata), .m_rresp(a_rresp), .m_rlast(a_rlast), .m_rvalid(a_rvalid),
    .m_rready(a_rready));
  axi_mem_model #(.IDW(ACP_IDW), .CHECK_ACE(1), .SAMEID_STALL(1), .WORDS(ACP_MEM_WORDS)) u_mem_acp (
    .clk(`ACP_CLK), .rstn(`ACP_RSTN), .lat_r(lat_r_dsu), .lat_w(lat_w_dsu),
    .awvalid(a_awvalid), .awready(a_awready), .awid(a_awid), .awaddr(a_awaddr), .awlen(a_awlen),
    .awsize(a_awsize), .awburst(a_awburst), .awcache(a_awcache), .awsnoop(a_awsnoop), .awdomain(a_awdomain),
    .awstashlpiden(a_awstashlpiden), .awstashlpid(a_awstashlpid),
    .wvalid(a_wvalid), .wready(a_wready), .wdata(a_wdata), .wstrb(a_wstrb), .wlast(a_wlast),
    .bvalid(a_bvalid), .bready(a_bready), .bid(a_bid), .bresp(a_bresp),
    .arvalid(a_arvalid), .arready(a_arready), .arid(a_arid), .araddr(a_araddr), .arlen(a_arlen),
    .arsize(a_arsize), .arburst(a_arburst), .arcache(a_arcache), .arsnoop(a_arsnoop), .ardomain(a_ardomain),
    .rvalid(a_rvalid), .rready(a_rready), .rid(a_rid), .rdata(a_rdata), .rlast(a_rlast), .rresp(a_rresp),
    .awakeup(a_awakeup), .syscoreq(a_syscoreq), .syscoack(a_syscoack), .acvalid(a_acvalid), .acready(a_acready),
    .acaddr(a_acaddr), .acvmidext(a_acvmidext), .acwakeup(a_acwakeup), .crvalid(a_crvalid), .crready(a_crready),
    .awatop(a_awatop), .awpbha(a_awpbha), .arpbha(a_arpbha), .awtagop(a_awtagop), .artagop(a_artagop),
    .wtag(a_wtag), .wtagupdate(a_wtagupdate), .rtag(a_rtag), .awstashnid(a_awstashnid), .awstashniden(a_awstashniden));

  // ---------------- AXI-Lite master (values driven after the edge, sampled by the DUT at the next edge)
  task axil_write(input [31:0] addr, input [31:0] data);
    reg aw_ok, w_ok;
    begin
      @(posedge ap_clk);
      s_axi_control_AWADDR <= addr; s_axi_control_AWVALID <= 1'b1;
      s_axi_control_WDATA <= data; s_axi_control_WSTRB <= {4{1'b1}}; s_axi_control_WVALID <= 1'b1;
      s_axi_control_BREADY <= 1'b1;
      aw_ok = 0; w_ok = 0;
      while (!(aw_ok && w_ok)) begin
        @(posedge ap_clk);
        if (s_axi_control_AWVALID && s_axi_control_AWREADY) begin aw_ok = 1; s_axi_control_AWVALID <= 1'b0; end
        if (s_axi_control_WVALID && s_axi_control_WREADY) begin w_ok = 1; s_axi_control_WVALID <= 1'b0; end
      end
      while (!s_axi_control_BVALID) @(posedge ap_clk);
      @(posedge ap_clk); s_axi_control_BREADY <= 1'b0;
    end
  endtask

`ifdef EFPGA_CTRL_PATH
  // ---------------- CPU side of the control path (dsu_clk): one AXI4-Lite access at a time, as a core's Device-memory
  // store / load would; the times are in ps (the first command, ap_start accepted, done seen by the CPU)
  integer ctl_cmd0_ps, ctl_start_ps, ctl_irq_ps, ctl_seen_ps;
  task ctl_write(input [31:0] addr, input [31:0] data);
    reg aw_ok, w_ok;
    begin
      @(posedge dsu_clk);
      ctl_awaddr <= addr; ctl_awvalid <= 1'b1; ctl_wdata <= data; ctl_wstrb <= 4'hf; ctl_wvalid <= 1'b1; ctl_bready <= 1'b1;
      if (ctl_cmd0_ps < 0) ctl_cmd0_ps = $time;
      aw_ok = 0; w_ok = 0;
      while (!(aw_ok && w_ok)) begin
        @(posedge dsu_clk);
        if (ctl_awvalid && ctl_awready) begin aw_ok = 1; ctl_awvalid <= 1'b0; end
        if (ctl_wvalid && ctl_wready) begin w_ok = 1; ctl_wvalid <= 1'b0; end
      end
      while (!ctl_bvalid) @(posedge dsu_clk);
      @(posedge dsu_clk); ctl_bready <= 1'b0;
    end
  endtask
  task ctl_read(input [31:0] addr, output [31:0] data);
    begin
      @(posedge dsu_clk);
      ctl_araddr <= addr; ctl_arvalid <= 1'b1; ctl_rready <= 1'b1;
      @(posedge dsu_clk);
      while (!ctl_arready) @(posedge dsu_clk);
      ctl_arvalid <= 1'b0;
      while (!ctl_rvalid) @(posedge dsu_clk);
      data = ctl_rdata;
      @(posedge dsu_clk); ctl_rready <= 1'b0;
    end
  endtask
`endif

  // ---------------- run
  integer start_ps;
  reg [8*8-1:0] ctl_done_mode; reg [31:0] ctl_st;
  initial begin
`ifdef EFPGA_CTRL_PATH
    ctl_awvalid = 0; ctl_wvalid = 0; ctl_arvalid = 0; ctl_rready = 0; ctl_bready = 0; ctl_awaddr = 0; ctl_wdata = 0;
    ctl_wstrb = 0; ctl_araddr = 0; ctl_cmd0_ps = -1; ctl_start_ps = -1; ctl_irq_ps = -1; ctl_seen_ps = -1;
    // CTRL_DONE: irq = the CPU learns the end from the accelerator's interrupt (taken without delay, M77) and then reads
    // the interrupt status register once; poll = the CPU reads the control register back to back until ap_done
    if (!$value$plusargs("CTRL_DONE=%s", ctl_done_mode)) ctl_done_mode = "irq";
`else
    s_axi_control_AWVALID = 0; s_axi_control_WVALID = 0; s_axi_control_ARVALID = 0; s_axi_control_RREADY = 0;
    s_axi_control_BREADY = 0; s_axi_control_AWADDR = 0; s_axi_control_WDATA = 0; s_axi_control_WSTRB = 0;
    s_axi_control_ARADDR = 0;
`endif
    if ($value$plusargs("CHAIN=%d", ci)) chain = (ci != 0);
    if (!$value$plusargs("LAT_R_PS=%d", lat_r_ps)) lat_r_ps = 0;
    if (!$value$plusargs("LAT_W_PS=%d", lat_w_ps)) lat_w_ps = 0;
    if (!$value$plusargs("TAIL_CYCLES=%d", tail)) tail = 200;
    if (!$value$plusargs("TIMEOUT_NS=%d", timeout_ns)) timeout_ns = 20000000;
    if (!$value$plusargs("BASE=%h", base)) base = 64'h0000_0000_1000_0000;
    if (!$value$plusargs("BUF_BYTES=%d", buf_bytes)) buf_bytes = 16384;
    if (!$value$plusargs("OUT=%s", out_file)) out_file = "out.hex";
    if ($value$plusargs("VCD=%s", vcd_file)) begin
      $dumpfile(vcd_file);
      $dumpvars(0, ap_clk, ap_start, ap_done,
        m_axi_gmem_rd_ARVALID, m_axi_gmem_rd_ARREADY, m_axi_gmem_rd_ARLEN, m_axi_gmem_rd_RVALID,
        m_axi_gmem_rd_RREADY, m_axi_gmem_rd_RLAST,
        m_axi_gmem_wr_AWVALID, m_axi_gmem_wr_AWREADY, m_axi_gmem_wr_AWLEN, m_axi_gmem_wr_AWADDR,
        m_axi_gmem_wr_WVALID, m_axi_gmem_wr_WREADY, m_axi_gmem_wr_WLAST, m_axi_gmem_wr_WSTRB, m_axi_gmem_wr_WDATA,
        m_axi_gmem_wr_BVALID, m_axi_gmem_wr_BREADY,
        // ACP side (clock converter -> adapter, dsu_clk): the write channel the whole-path power run checks (2026-10-25)
        dsu_clk, cm_awvalid, cm_awready, cm_awaddr, cm_awlen, cm_wvalid, cm_wready, cm_wdata, cm_wstrb, cm_wlast);
    end
    #2;
    lat_r_ap = cycles(lat_r_ps, ap_ps); lat_w_ap = cycles(lat_w_ps, ap_ps);
`ifdef EFPGA_NO_CDC
    lat_r_dsu = cycles(lat_r_ps, ap_ps); lat_w_dsu = cycles(lat_w_ps, ap_ps);
`else
    lat_r_dsu = cycles(lat_r_ps, dsu_ps); lat_w_dsu = cycles(lat_w_ps, dsu_ps);
`endif
    $display("EFPGA_ACP_CONFIG chain=%0d ap_period_ps=%0d dsu_period_ps=%0d dsu_phase_ps=%0d lat_r_ps=%0d lat_w_ps=%0d lat_r_ap=%0d lat_w_ap=%0d lat_r_dsu=%0d lat_w_dsu=%0d",
             chain, ap_ps, dsu_ps, dsu_phase, lat_r_ps, lat_w_ps, lat_r_ap, lat_w_ap, lat_r_dsu, lat_w_dsu);
    repeat (20) @(posedge ap_clk);
    ap_rst_n <= 1'b1;
    @(posedge dsu_clk); dsu_rst_n <= 1'b1;
    repeat (20) @(posedge ap_clk);
    for (ci = 0; ci < N_ARGS; ci = ci + 1) begin : args
      reg [63:0] a;
      a = base + ci * buf_bytes;
      // any number of pointer arguments (2026-10-25): offsets from the generated dut_regs.vh (arg_off)
      // 32-bit pointers (PTR_ADDR64 = 0, HLS -m_axi_addr64=false, study ifc_a32, M57): one register per argument; the
      // buffer must then lie below 4 GiB
      if (!PTR_ADDR64 && a[63:32] != 0) begin
        $display("EFPGA_ACP_ERROR 32-bit pointer registers but argument %0d at 0x%h is above 4 GiB", ci, a); finish_run(1);
      end
`ifdef EFPGA_CTRL_PATH
      ctl_write(arg_off(ci, 0), a[31:0]);
      if (PTR_ADDR64) ctl_write(arg_off(ci, 1), a[63:32]);
`else
      axil_write(arg_off(ci, 0), a[31:0]);
      if (PTR_ADDR64) axil_write(arg_off(ci, 1), a[63:32]);
`endif
    end
`ifdef EFPGA_CTRL_PATH
    ctl_write(32'h04, 32'h1);         // GIE
    ctl_write(32'h08, 32'h1);         // IER: ap_done
    ctl_write(32'h00, 32'h1);         // ap_start
    ctl_start_ps = $time;
    start_ps = $time;
    if (ctl_done_mode == "poll") begin
      ctl_st = 0;
      while (!ctl_st[1]) begin
        ctl_read(32'h00, ctl_st);     // ap_ctrl: bit 1 = ap_done
        if (($time - start_ps) / 1000 > timeout_ns) begin
          $display("EFPGA_ACP_ERROR timeout after %0d ns without ap_done (polling)", timeout_ns); finish_run(1);
        end
      end
      ctl_seen_ps = $time;
    end else begin
      while (interrupt !== 1'b1) begin
        @(posedge dsu_clk);
        if (($time - start_ps) / 1000 > timeout_ns) begin
          $display("EFPGA_ACP_ERROR timeout after %0d ns without the interrupt", timeout_ns); finish_run(1);
        end
      end
      ctl_irq_ps = $time;
      ctl_read(32'h0c, ctl_st);       // ISR: bit 0 = ap_done; the CPU knows the result is ready
      ctl_seen_ps = $time;
      if (!ctl_st[0]) begin $display("EFPGA_ACP_ERROR interrupt without ISR bit ap_done"); finish_run(1); end
      ctl_write(32'h0c, 32'h1);       // clear the ISR bit (toggle on write), after the time is taken
    end
    $display("EFPGA_CTRL mode=%0s cmd0_ps=%0d start_ps=%0d irq_ps=%0d seen_ps=%0d", ctl_done_mode, ctl_cmd0_ps, ctl_start_ps,
             ctl_irq_ps, ctl_seen_ps);
`else
    axil_write(32'h04, 32'h1);        // GIE
    axil_write(32'h08, 32'h1);        // IER: ap_done
    axil_write(32'h00, 32'h1);        // ap_start
    start_ps = $time;
    while (interrupt !== 1'b1) begin
      @(posedge ap_clk);
      if (($time - start_ps) / 1000 > timeout_ns) begin
        $display("EFPGA_ACP_ERROR timeout after %0d ns without ap_done", timeout_ns); finish_run(1);
      end
      // a W burst whose WLAST does not match its AWLEN cannot recover: stop now instead of at the timeout
      if (u_mem_acp.err_wlast + u_mem_wr.err_wlast > 0) begin
        $display("EFPGA_ACP_ERROR WLAST mismatch at %0t ps, stopped early", $time); finish_run(1);
      end
    end
`endif
    $display("EFPGA_ACP_DONE at %0t ps", $time);
    repeat (tail) @(posedge ap_clk);
    finish_run(0);
  end

  task finish_run(input integer timed_out);
    integer w0;
    begin
      w0 = ((N_ARGS - 1) * buf_bytes) / 32;
      if (chain) $writememh(out_file, u_mem_acp.mem, w0, w0 + buf_bytes / 32 - 1);
      else       $writememh(out_file, u_mem_wr.mem, w0, w0 + buf_bytes / 32 - 1);
      $display("EFPGA_ACP_MEM rd n_ar=%0d n_r=%0d err_range=%0d err_acp=%0d", u_mem_rd.n_ar, u_mem_rd.n_r,
               u_mem_rd.err_range, u_mem_rd.err_acp);
      $display("EFPGA_ACP_MEM wr n_aw=%0d n_w=%0d n_b=%0d err_range=%0d err_acp=%0d ptl_strb=%0d err_wlast=%0d",
               u_mem_wr.n_aw, u_mem_wr.n_w, u_mem_wr.n_b, u_mem_wr.err_range, u_mem_wr.err_acp,
               u_mem_wr.n_ptl_strb, u_mem_wr.err_wlast);
      $display("EFPGA_ACP_MEM acp n_ar=%0d n_r=%0d n_aw=%0d n_w=%0d n_b=%0d err_range=%0d err_acp=%0d err_ace=%0d ptl_strb=%0d err_wlast=%0d n_stash=%0d",
               u_mem_acp.n_ar, u_mem_acp.n_r, u_mem_acp.n_aw, u_mem_acp.n_w, u_mem_acp.n_b,
               u_mem_acp.err_range, u_mem_acp.err_acp, u_mem_acp.err_ace, u_mem_acp.n_ptl_strb,
               u_mem_acp.err_wlast, u_mem_acp.n_stash);
`ifdef EFPGA_WHOLE
      // whole-path power (PP_WHOLE): the adapter is its routed netlist, its internal counters do not exist -> -1
      // (not observable); the output is checked on the ACP side instead (flow/acp/path_power.sh)
      $display("EFPGA_ACP_MEM ids id_remap=%0d err_order=%0d n_remap_ar=%0d n_remap_aw=%0d sameid_wait_ar=%0d sameid_wait_aw=%0d max_out_r=%0d max_out_w=%0d",
               id_remap, -1, -1, -1, u_mem_acp.n_sameid_wait_ar,
               u_mem_acp.n_sameid_wait_aw, u_mem_acp.max_out_r, u_mem_acp.max_out_w);
      // audit additions (report §7.3.6): tie-offs / DVM never used (err_tieoff, n_dvm must be 0), wake-up waits,
      // out-of-order responses served by the ACP model and seen by the adapter's reorder buffer
      $display("EFPGA_ACP_MEM audit reorder=%0d wakeup=%0d ooo=%0d err_tieoff=%0d err_dvm=%0d n_wakeup_wait=%0d n_ooo_served=%0d n_ooo_r=%0d n_ooo_w=%0d",
               reorder, u_mem_acp.wait_wakeup, u_mem_acp.ooo, u_mem_acp.err_tieoff, -1,
               u_mem_acp.n_wakeup_wait, u_mem_acp.n_ooo_served, -1, -1);
`else
      $display("EFPGA_ACP_MEM ids id_remap=%0d err_order=%0d n_remap_ar=%0d n_remap_aw=%0d sameid_wait_ar=%0d sameid_wait_aw=%0d max_out_r=%0d max_out_w=%0d",
               id_remap, u_adapter.err_order, u_adapter.n_remap_ar, u_adapter.n_remap_aw, u_mem_acp.n_sameid_wait_ar,
               u_mem_acp.n_sameid_wait_aw, u_mem_acp.max_out_r, u_mem_acp.max_out_w);
      // audit additions (report §7.3.6): tie-offs / DVM never used (err_tieoff, n_dvm must be 0), wake-up waits,
      // out-of-order responses served by the ACP model and seen by the adapter's reorder buffer
      $display("EFPGA_ACP_MEM audit reorder=%0d wakeup=%0d ooo=%0d err_tieoff=%0d err_dvm=%0d n_wakeup_wait=%0d n_ooo_served=%0d n_ooo_r=%0d n_ooo_w=%0d",
               reorder, u_mem_acp.wait_wakeup, u_mem_acp.ooo, u_mem_acp.err_tieoff, u_adapter.n_dvm,
               u_mem_acp.n_wakeup_wait, u_mem_acp.n_ooo_served, u_adapter.n_ooo_r, u_adapter.n_ooo_w);
`endif
      // access pattern of the accelerator on the ACP (owner 2026-10-21): which scenarios can occur, measured
      $display("EFPGA_ACP_MEM access n_reread=%0d n_rd_after_wr=%0d n_wr_after_rd=%0d n_rewrite=%0d lines_rd=%0d lines_wr=%0d ptl_strb=%0d",
               u_mem_acp.n_reread, u_mem_acp.n_rd_after_wr, u_mem_acp.n_wr_after_rd, u_mem_acp.n_rewrite,
               u_mem_acp.lines_rd, u_mem_acp.lines_wr, u_mem_acp.n_ptl_strb);
      $display("EFPGA_ACP_END timeout=%0d", timed_out);
      $finish;
    end
  endtask
endmodule
