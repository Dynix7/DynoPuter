source $::env(SCRIPTS_DIR)/openroad/common/pdn_cfg.tcl

define_pdn_grid \
    -macro \
    -instances {u_sram_ctrl.sram_inst_0 u_sram_ctrl.sram_inst_1} \
    -name sram_macro_grid \
    -starts_with POWER \
    -halo "10.0 10.0"

add_pdn_connect \
    -grid sram_macro_grid \
    -layers "Metal4 Metal3"