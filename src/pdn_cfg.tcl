source $::env(SCRIPTS_DIR)/openroad/common/set_global_connections.tcl
set_global_connections


set_voltage_domain -name CORE -power $::env(VDD_PIN) -ground $::env(GND_PIN)


proc get_pdn_var {new_name old_name default_val} {
    if {[info exists ::env($new_name)]} { return $::env($new_name) }
    if {[info exists ::env($old_name)]} { return $::env($old_name) }
    return $default_val
}

set vertical_layer [get_pdn_var PDN_VERTICAL_LAYER FP_PDN_VERTICAL_LAYER Metal4]
set vertical_width [get_pdn_var PDN_VWIDTH FP_PDN_VWIDTH 1.6]
set vertical_pitch [get_pdn_var PDN_VPITCH FP_PDN_VPITCH 38.87]
set vertical_offset [get_pdn_var PDN_VOFFSET FP_PDN_VOFFSET 16.32]

set rail_layer [get_pdn_var PDN_RAIL_LAYER FP_PDN_RAIL_LAYER Metal1]
set rail_width [get_pdn_var PDN_RAIL_WIDTH FP_PDN_RAIL_WIDTH 0.9]
set enable_rails [get_pdn_var PDN_ENABLE_RAILS FP_PDN_ENABLE_RAILS 1]

set h_halo [get_pdn_var PDN_HORIZONTAL_HALO FP_PDN_HORIZONTAL_HALO 2.0]
set v_halo [get_pdn_var PDN_VERTICAL_HALO FP_PDN_VERTICAL_HALO 2.0]


define_pdn_grid \
    -name stdcell_grid \
    -starts_with POWER \
    -voltage_domain CORE \
    -pins $vertical_layer


add_pdn_stripe \
    -grid stdcell_grid \
    -layer $vertical_layer \
    -width $vertical_width \
    -pitch $vertical_pitch \
    -offset $vertical_offset \
    -starts_with POWER


if { $enable_rails == 1 } {
    add_pdn_stripe \
        -grid stdcell_grid \
        -layer $rail_layer \
        -width $rail_width \
        -followpins \
        -starts_with POWER


    add_pdn_connect \
        -grid stdcell_grid \
        -layers "$rail_layer $vertical_layer"
}

define_pdn_grid \
    -macro \
    -default \
    -name sram_macro_grid \
    -starts_with POWER \
    -halo "$h_halo $v_halo"


add_pdn_connect \
    -grid sram_macro_grid \
    -layers "Metal3 Metal4"


add_pdn_connect \
    -grid sram_macro_grid \
    -layers "Metal2 Metal3"