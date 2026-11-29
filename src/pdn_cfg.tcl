source $::env(SCRIPTS_DIR)/openroad/common/pdn_cfg.tcl


add_global_connection -net $::env(VDD_NET) -inst_pattern {u_sram_ctrl\.sram_inst_0} -pin_pattern {VDD} -power
add_global_connection -net $::env(GND_NET) -inst_pattern {u_sram_ctrl\.sram_inst_0} -pin_pattern {VSS} -ground

add_global_connection -net $::env(VDD_NET) -inst_pattern {u_sram_ctrl\.sram_inst_1} -pin_pattern {VDD} -power
add_global_connection -net $::env(GND_NET) -inst_pattern {u_sram_ctrl\.sram_inst_1} -pin_pattern {VSS} -ground

global_connect


define_pdn_grid -macro -instances {u_sram_ctrl.sram_inst_0 u_sram_ctrl.sram_inst_1} -name sram_macro_grid -starts_with POWER -halo "1.0 1.0"
add_pdn_connect -grid sram_macro_grid -layers "Metal4 Metal3"