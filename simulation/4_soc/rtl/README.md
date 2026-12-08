# Our own Verilog of the SoC path

The FPGA design itself is made by Vitis HLS (`../../3_fpga/`). Everything between the accelerator and the CPU's memory that
no AMD IP provides is written by us, in these files. Every SoC time in this repository (column `T_soc_us`, chain 1) and
every check that the routed netlist gives the same output as the RTL comes from a simulation with these files, in the Vivado
simulator (xsim).

| file | what it is |
|---|---|
| `tb_acp_path.v` | the testbench of the whole SoC path: the accelerator's two AXI ports -> clock converter (AMD IP, 100 MHz -> 2 GHz) -> ACE5-Lite adapter -> memory model at the CPU's ACP port; also the CPU's control path (register writes, interrupt). `+CHAIN=0` = the accelerator straight on the memory model (no IP path), `+CHAIN=1` = the full path |
| `axi_mem_model.v` | the memory at the ACP port. Read: the first data beat comes **L_r** clocks after the read address; write: the answer (B) comes **L_w** clocks after the last data beat (WLAST), for every request separately and overlapping. In the worst case used here L_r = L_w = 6 FPGA clocks (51.28 ns, `../estimation_method_dram_case.md`). It also checks the ACP rules (burst length, alignment, full write strobes) |
| `ace5lite_adapter.v` | AXI4 -> ACE5-Lite: adds the coherency attributes the ACP needs (ReadOnce, WriteUniqueFull, cache attributes); combinational, 0 clocks |
| `tb_adapter_unit.v` | an independent unit test of the adapter (random traffic, out-of-order answers, every attribute checked against the Arm documents) |

The testbench includes three small files that are generated for each design from its HLS RTL (port names, register
offsets, buffer sizes: `dut_glue.vh`, `dut_regs.vh`, `chain_glue.vh`). The script that makes them, the memory image of
the inputs and the scripts that run everything are in the project repository that produced these results
(eFPGA-CPU, `flow/acp/`); these four files are copies of it at commit bc5ca9b9.

Why the time comes from this testbench and not from the Vitis C/RTL co-simulation: Vitis' own memory model counts the
write latency from the write **address** (`wr`) or answers the writes one after another (`wbrsp`), so no stall file can
give "answer 6 clocks after the last data" for every design; `axi_mem_model.v` does exactly that. The co-simulation is
still run, to check that the RTL computes the right output.
