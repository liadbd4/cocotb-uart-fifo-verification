// UART receiver: 8N1, LSB first, mid-bit sampling, 2-flop input synchronizer.
// rx_valid pulses for one cycle with the received byte on rx_data.
// framing_error pulses instead if the stop bit is not high.
module uart_rx #(
    parameter CLKS_PER_BIT = 16
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       rx,
    output reg  [7:0] rx_data,
    output reg        rx_valid,
    output reg        framing_error
);
    localparam S_IDLE  = 2'd0;
    localparam S_START = 2'd1;
    localparam S_DATA  = 2'd2;
    localparam S_STOP  = 2'd3;

    reg rx_sync1, rx_sync2;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin rx_sync1 <= 1'b1; rx_sync2 <= 1'b1; end
        else begin rx_sync1 <= rx; rx_sync2 <= rx_sync1; end
    end

    reg [1:0] state;
    reg [$clog2(CLKS_PER_BIT)-1:0] clk_cnt;
    reg [2:0] bit_idx;
    reg [7:0] shift;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= S_IDLE; rx_data <= 8'd0; rx_valid <= 1'b0;
            framing_error <= 1'b0; clk_cnt <= 0; bit_idx <= 0; shift <= 8'd0;
        end else begin
            rx_valid <= 1'b0;
            framing_error <= 1'b0;
            case (state)
                S_IDLE: begin
                    clk_cnt <= 0; bit_idx <= 0;
                    if (!rx_sync2) state <= S_START;
                end
                S_START: begin
                    // Sample at mid start-bit; reject glitches.
                    if (clk_cnt == (CLKS_PER_BIT/2) - 1) begin
                        clk_cnt <= 0;
                        state <= rx_sync2 ? S_IDLE : S_DATA;
                    end else clk_cnt <= clk_cnt + 1'b1;
                end
                S_DATA: begin
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 0;
                        shift[bit_idx] <= rx_sync2;
                        if (bit_idx == 3'd7) state <= S_STOP;
                        else bit_idx <= bit_idx + 1'b1;
                    end else clk_cnt <= clk_cnt + 1'b1;
                end
                S_STOP: begin
                    if (clk_cnt == CLKS_PER_BIT - 1) begin
                        clk_cnt <= 0;
                        state <= S_IDLE;
                        if (rx_sync2) begin
                            rx_data <= shift;
                            rx_valid <= 1'b1;
                        end else begin
                            framing_error <= 1'b1;
                        end
                    end else clk_cnt <= clk_cnt + 1'b1;
                end
                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
