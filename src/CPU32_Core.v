/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */


`default_nettype none
`include "defines.vh"

module CPU32_Core(
    input wire clk,
    input wire rst_n,
    input wire en,

    output reg mem_req, // to request a read or write
    output reg mem_wq, // 1 for write and 0 to read
    output reg [WORD_WIDTH-1:0] mem_addr, // the target address

    output reg [WORD_WIDTH-1:0] mem_wdata, //data to write
    input wire [WORD_WIDTH-1:0] mem_rdata, //data to read

    input wire mem_ready, // asserted when memory operation is done

    //IO out and debug
    output reg halt, //high when halted
    output reg out_sig, // pulse when io out
    output reg [WORD_WIDTH-1:0] out_data, //32 bit, might just decide to use lower 16 bits
    input wire [7:0] in_data, //input pins
    output reg [WORD_WIDTH-1:0] pc
);

integer i;

//state machine for cpu, mostly memory waiting slop
localparam [2:0]
    STATE_FETCH_REQ = 3'd0, //fetch operations
    STATE_FETCH_WAIT = 3'd1,
    STATE_EXEC = 3'd2, 
    STATE_MEM_WAIT = 3'd3,
    STATE_HALT = 3'd4;

reg [2:0] state;
reg flag_z; //zero flag
reg flag_c; //carry flag

reg mem_is_load; //1 = load, 0 = store
reg mem_is_stack; //1 = stack operation, 0 = no stack operation

reg [WORD_WIDTH-1:0] instr; // instruction finally
reg [WORD_WIDTH-1:0] regs [0:REG_SIZE-1];
reg [WORD_WIDTH-1:0] sp; //stack pointer, points to last occupied addressed

//Decoding the instruction
wire [5:0] opcode = instr[OPCODE_MSB:OPCODE_LSB]; //opcode mentioned

wire [4:0] ra = instr[RA_MSB:RA_LSB];
wire [4:0] rb = instr[RB_MSB:RB_LSB];
wire [4:0] rc = instr[RC_MSB:RC_LSB];


wire [WORD_WIDTH-1:0] reg_a_data = (ra == 5'd0) ? 32'd0 : regs[ra];
wire [WORD_WIDTH-1:0] reg_b_data = (rb == 5'd0) ? 32'd0 : regs[rb];
wire [WORD_WIDTH-1:0] reg_c_data = (rc == 5'd0) ? 32'd0 : regs[rc];

wire[15:0] imm16 = instr[IMM_MSB:IMM_LSB]; //for instructions like ADDI
wire[25:0] addr26 = instr[ADDR_MSB:ADDR_LSB]; // jump instructions and memory


// wires for alu operations

//addition
wire [WORD_WIDTH-1:0] addi_imm_ext = {{16{imm16[15]}}, imm16};
wire [WORD_WIDTH-1:0] alu_add_op1  = (opcode == OP_ADDI) ? reg_a_data : reg_b_data;
wire [WORD_WIDTH-1:0] alu_add_op2  = (opcode == OP_ADDI) ? addi_imm_ext : reg_c_data;

wire [WORD_WIDTH:0] sum33 = {1'b0, alu_add_op1} + {1'b0, alu_add_op2}; // account for the overflow for addition

//subtraction
wire [WORD_WIDTH:0] sub33 = {1'b0, reg_b_data} - {1'b0, reg_c_data};

wire [WORD_WIDTH-1:0] mult_res = reg_b_data * reg_c_data;

//bitwise
wire [WORD_WIDTH-1:0] bitwise_xor = reg_b_data ^ reg_c_data;
wire [WORD_WIDTH-1:0] bitwise_and = reg_b_data & reg_c_data;
wire [WORD_WIDTH-1:0] bitwise_andi = reg_b_data & {16'h0000, imm16};
wire [WORD_WIDTH-1:0] bitwise_or = reg_b_data | reg_c_data;
wire [WORD_WIDTH-1:0] bitwise_not = ~reg_b_data;

// shift left and right
wire [WORD_WIDTH-1:0] shl_res = reg_b_data << reg_c_data[4:0];
wire shl_carry = reg_c_data[31];

wire [WORD_WIDTH-1:0] shr_res = reg_b_data >> reg_c_data[4:0];
wire shr_carry = reg_c_data[0];

wire [WORD_WIDTH-1:0] sra_res = $signed(reg_b_data) >>> reg_c_data[4:0]; // for signed values so it extends the bit

//alu mux for outputs for optimization
reg [WORD_WIDTH-1:0] alu_out;

always @(*) begin
    case (opcode)
        OP_ADD: alu_out = sum33[WORD_WIDTH-1:0];
        OP_ADDI: alu_out = sum33[WORD_WIDTH-1:0];
        OP_SUB: alu_out = sub33[WORD_WIDTH-1:0];
        OP_MUL: alu_out = mult_res;

        OP_XOR: alu_out = bitwise_xor;
        OP_AND: alu_out = bitwise_and;
        OP_AND_IMM = alu_out = bitwise_andi;
        OP_OR: alu_out = bitwise_or;
        OP_NOT: alu_out = bitwise_not;

        OP_SHL: alu_out = shl_res;
        OP_SHR: alu_out = shr_res;
        OP_SRA: alu_out = sra_res;

        OP_LI: alu_out = {16'h0000, imm16};
        OP_LUI: lu_out = {imm16, 16'h0000};
        OP_MOV: alu_out = reg_c_data;
        OP_CMP: alu_out = sub33[WORD_WIDTH-1:0];
                

        default: alu_out = 32'h00000000; 
    endcase
end

wire alu_is_zero = (alu_out == 32'h00000000);

wire [WORD_WIDTH-1:0] branch_offset = {{16{imm16[15]}}, imm16}; //sign extended good sahur
wire [WORD_WIDTH-1:0] branch_target = pc + branchoffset;

wire [WORD_WIDTH-1:0] jump_target = {6'd0, addr26};

//conditionals for all the branching stuff
wire cond_beq = (reg_b_data == reg_c_data);
wire cond_bne = (reg_b_data != reg_c_data);
wire cond_blt = ($signed(reg_b_data) < $signed(reg_c_data));
wire cond_bge = !cond_blt;
wire cond_bltu = (reg_b_data < reg_c_data);
wire cond_bgeu = !cond_bltu;


//mux optimization for incrementing pc
reg [WORD_WIDTH-1:0] next_pc;

always @(*) begin
    next_pc = pc + 32'd1;
    
    case (state)
        STATE_EXEC: begin
            case (opcode)
                //op codes where behavior diff from default
                OP_JMP: next_pc = {4'd0, addr12};
                OP_JMP_PTR: next_pc = reg_b_data;

                OP_BEQ: next_pc = cond_beq ? next_pc = branch_target : (pc + 32'd1);
                OP_BNE: next_pc = cond_bne ? next_pc = branch_target : (pc + 32'd1);
                OP_BLT: next_pc = cond_blt ? next_pc = branch_target : (pc + 32'd1);
                OP_BGE: next_pc = cond_bge ? next_pc = branch_target : (pc + 32'd1);

                OP_BLTU: next_pc = cond_bltu ? next_pc = branch_target : (pc + 32'd1);
                OP_BGEU: next_pc = cond_bgeu ? next_pc = branch_target : (pc + 32'd1);

                //memory stuff so it holds opcode
                OP_LOAD: next_pc = pc;
                OP_STORE: next_pc = pc;

                OP_LDR_PTR: next_pc = pc;
                OP_STR_PTR: next_pc = pc;

                OP_PUSH: next_pc = pc;
                OP_POP: next_pc = pc;

                //will be incremented after memory op
                OP_CALL: next_pc = pc;
                OP_RET: next_pc = pc;

                OP_HALT: next_pc = pc;

                default: next_pc = pc + 32'd1;
            endcase
        end

        STATE_MEM_WAIT: begin
            if (mem_ready) begin
                if (opcode == OP_CALL) begin
                    next_pc = jump_target;
                end else if (opcode == OP_RET) begin
                    next_pc = mem_rdata;
                end else begin
                    next_pc = pc + 31'd1;
                end
            end else begin
                next_pc = pc;
            end
        end

        default: begin
            next_pc = pc;
        end
    endcase
end



//start logic fr
always @(posedge clk or negedge rst_n) begin
    //resets everything to default
    if (!rst_n) begin
        state <= STATE_FETCH_REQ;
        flag_z <= 1'b0;
        flag_c <= 1'b0;

        mem_is_load <= 1'b0;
        mem_is_stack <= 1'b0;

        instr <= {WORD_WIDTH{1'b0}};
        sp <= SP_START;
        pc <= {WORD_WIDTH{1'b0}};

        mem_req <= 1'b0;
        mem_wq <= 1'b0;
        mem_addr <= {WORD_WIDTH{1'b0}};
        mem_wdata <= {WORD_WIDTH{1'b0}};

        halt <= 1'b0;
        out_sig <= 1'b0;
        out_data <= {WORD_WIDTH{1'b0}};

        for (i = 0; i < REG_SIZE; i = i + 1) begin
            regs[i] <= 32'd0;
        end
    end else begin
        out_sig <= 1'b0;
        
        //logic
        case (state)
            //request instruction
            STATE_FETCH_REQ: begin
                if (en) begin
                    mem_req <= 1'b1;
                    mem_wq <= 1'b0;
                    mem_addr <= pc;
                    state <= STATE_FETCH_WAIT;
                end
            end
            
            STATE_FETCH_WAIT: begin
                if (mem_ready) begin
                    mem_req <= 1'b0;
                    mem_wq <= 1'b0;
                    instr <= mem_rdata;
                    state <= STATE_EXEC;
                end
            end

            STATE_EXEC: begin
                case (opcode)
                    //does nothing moves to next instruction
                    OP_NOP: begin 
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    // halts
                    OP_HALT: begin
                        halt <= 1'b1;
                        state <= STATE_HALT;
                    end

                    //adds, reg[ra] = reg[rb] + reg[rc]
                    OP_ADD: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_c <= sum33[33];
                        flag_z <= alu_is_zero;

                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;

                    end

                    //reg[ra] = reg[rb] - reg[rc]
                    OP_SUB: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_c <= sub33[33]; //1 means borrow
                        flag_z <= alu_is_zero;
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end
                    
                    // reg[ra] = reg[ra] + immediate
                    OP_ADDI: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_c <= sum33[33];
                        flag_z <= alu_is_zero;
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end


                    OP_MUL: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= reg_b_data * reg_c_data;
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    //Bitwise Operations
                    OP_XOR: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_z <= alu_is_zero;
                        flag_c <= 1'b0; //sets to zero cuz bitwise dont have carry
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_AND: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_z <= alu_is_zero;
                        flag_c <= 1'b0; //sets to zero cuz bitwise dont have carry
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_AND_IMM: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        pc <= next_pc;
                        state = STATE_FETCH_REQ;
                    end

                    OP_OR: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_z <= alu_is_zero;
                        flag_c <= 1'b0; //sets to zero cuz bitwise dont have carry
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_NOT: begin
                        if (ra != 5'd0) begin
                            regs[ra] <= alu_out;
                        end
                        flag_z <= alu_is_zero;
                        flag_c <= 1'b0; //sets to zero cuz bitwise dont have carry
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_SHL: begin
                        if (ra != 5'd1) begin
                            regs[ra] <= alu_out;
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_SHR: begin
                        if (ra != 5'd1) begin
                            regs[ra] <= alu_out;
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end


                    OP_SRA: begin
                        if (ra != 5'd1) begin
                            regs[ra] <= alu_out;
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    //loads 16 bit immediate to reg[ra] lower bits
                    OP_LI: begin
                        if (ra != 5'd0) begin // prevents writing to reg[0] cuz its a zero register
                            regs[ra] <= alu_out; // converts to 16bit to 32bit top 16 bits are zero
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_LUI: begin
                        if (ra != 5'd0) begin 
                            regs[ra] <= alu_out; 
                        end
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    //Read/write memory
                    OP_LOAD: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b0;


                        mem_addr <= {16'd0, imm16};
                        state <= STATE_MEM_WAIT;
                    end

                    OP_STORE: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b1;

                        mem_wdata <= reg_a_data;
                        mem_addr <= {16'd0, imm16};
                        state <= STATE_MEM_WAIT;
                    end

                    OP_LDR_PTR: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b0;

                        mem_addr <= reg_b_data;
                        state <= STATE_MEM_WAIT;
                    end

                    OP_STR_PTR: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b1;

                        mem_addr <= reg_a_data;
                        mem_wdata <= reg_b_data;
                        state <= STATE_MEM_WAIT;
                    end

                    OP_PUSH: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b1;

                        mem_wdata <= reg_b_data;
                        mem_addr <= sp - 32'd1;
                        state <= STATE_MEM_WAIT
                    end

                    OP_POP: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b0;

                        mem_addr <= sp;
                        state <= STATE_MEM_WAIT;
                    end
                    //Jumps
                    OP_JMP: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_JMP_PTR: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BEQ: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BNE: begin 
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BLT: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BGE: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BLTU: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_BGEU: begin
                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_CALL: begin //push next pc into stack 
                        mem_req <= 1'b1;
                        mem_wq <= 1'b1;

                        mem_wdata <= pc + 32'd1;
                        mem_addr <= sp - 32'd1; 
                        state <= STATE_MEM_WAIT;
                    end

                    OP_RET: begin
                        mem_req <= 1'b1;
                        mem_wq <= 1'b0;

                        mem_addr <= sp;
                        state <= STATE_MEM_WAIT;
                    end

                    OP_MOV: begin 
                        if (rb != 5'd0) begin
                            regs[rb] <= alu_out;
                        end
                        flag_z <= alu_is_zero;

                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_CMP: begin
                        flag_c <= sub33[32]; // flag_c = 1 when rc > rb
                        flag_z <= alu_is_zero;

                        pc <= next_pc;
                        state <= STATE_FETCH_REQ;
                    end

                    OP_EXT: begin
                        case (sub_opcode)

                            SUB_OP_PUSH: begin //push regs[rb] onto the stack
                                mem_req <= 1'b1;
                                mem_wq <= 1'b1;
                                mem_is_load <= 1'b0;
                                mem_is_stack <= 1'b1;

                                mem_wdata <= reg_b_data;
                                mem_addr <= sp - 16'h0001;
                                
                                state <= STATE_MEM_WAIT;
                            end

                            SUB_OP_POP: begin // pop value at sp and put in regs[rb]
                                mem_req <= 1'b1;
                                mem_wq <= 1'b0;
                                mem_is_load <= 1'b1;
                                mem_is_stack <= 1'b1;

                                mem_addr <= sp;
                                state <= STATE_MEM_WAIT;
                            end

                            // Does shift of regs[rc] then stores in regs[rb]
                            SUB_OP_SHL: begin
                                if (rb != 5'd0) begin
                                    regs[rb] <= alu_out;
                                end
                                flag_c <= shl_carry;
                                flag_z <= alu_is_zero;
                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end

                            SUB_OP_SHR: begin
                                if (rb != 5'd0) begin
                                    regs[rb] <= alu_out;
                                end
                                flag_c <= shr_carry;
                                flag_z <= alu_is_zero;
                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end

                            //moves value at rc to rb. aka rc -> rb
                            SUB_OP_MOV: begin 
                                if (rb != 5'd0) begin
                                    regs[rb] <= alu_out;
                                end
                                flag_z <= alu_is_zero;

                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end

                            //compares rc vs rb
                            SUB_OP_CMP: begin
                                flag_c <= sub17[16]; // flag_c = 1 when rc > rb
                                flag_z <= alu_is_zero;

                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end

                            // takes value at rb as output
                            SUB_OP_OUT: begin
                                out_data <= reg_b_data;
                                out_sig <= 1'b1;
                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end

                            SUB_OP_IN: begin
                                if (rb != 5'd0) begin
                                    regs[rb] <= {8'h00, in_data};
                                end
                                pc <= next_pc;
                                state <= STATE_FETCH_REQ;
                            end
                            default: begin //halts if nothing matches for sub_opcode
                                halt <= 1'b1;
                                state <= STATE_HALT;
                            end
                        endcase
                    end
                    default: begin //halts if nothing matches for opcode
                        halt <= 1'b1;
                        state <= STATE_HALT;
                    end
                endcase
            end


            STATE_MEM_WAIT: begin
                if (mem_ready) begin
                    if (mem_is_load) begin
                        if (ra != 5'd0 && !mem_is_stack) begin
                            regs[ra] <= mem_rdata;
                        end
                        if (mem_is_stack) begin
                            sp <= sp + 16'h0001; // increase stack pointer cuz value removed/popped
                            if (rb != 5'd0) begin
                                regs[rb] <= mem_rdata;
                            end
                        end
                    end else if (mem_is_stack) begin
                        sp <= sp - 16'h0001;
                    end
                    mem_req <= 1'b0;
                    mem_wq <= 1'b0;
                    mem_is_load <= 1'b0;
                    mem_is_stack <= 1'b0;

                    pc <= next_pc;
                    state <= STATE_FETCH_REQ;
                end
            end

            STATE_HALT: begin
                halt <= 1'b1;
                mem_req <= 1'b0;
            end

            default: begin
                halt <= 1'b1;
                mem_req <= 1'b0;
                state <= STATE_HALT;
            end
        endcase

    end
end


endmodule