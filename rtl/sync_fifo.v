// Synchronous FIFO with registered read data.
// Parameters: WIDTH - data width, DEPTH - number of entries (power of 2).
// Interface: assert wr_en with din to push (ignored when full),
//            assert rd_en to pop; dout is valid the cycle after rd_en.
module sync_fifo #(
    parameter WIDTH = 8,
    parameter DEPTH = 16
) (
    input  wire             clk,
    input  wire             rst_n,
    input  wire             wr_en,
    input  wire             rd_en,
    input  wire [WIDTH-1:0] din,
    output reg  [WIDTH-1:0] dout,
    output wire             full,
    output wire             empty,
    output wire [$clog2(DEPTH):0] count
);
    localparam PTR_W = $clog2(DEPTH);

    reg [WIDTH-1:0] mem [0:DEPTH-1];
    reg [PTR_W-1:0] wptr, rptr;
    reg [PTR_W:0]   cnt;

    assign full  = (cnt == DEPTH);
    assign empty = (cnt == 0);
    assign count = cnt;

    wire do_wr = wr_en && !full;
    wire do_rd = rd_en && !empty;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wptr <= {PTR_W{1'b0}};
            rptr <= {PTR_W{1'b0}};
            cnt  <= {(PTR_W+1){1'b0}};
            dout <= {WIDTH{1'b0}};
        end else begin
            if (do_wr) begin
                mem[wptr] <= din;
                wptr <= wptr + 1'b1;
            end
            if (do_rd) begin
                dout <= mem[rptr];
                rptr <= rptr + 1'b1;
            end
            case ({do_wr, do_rd})
                2'b10:   cnt <= cnt + 1'b1;
                2'b01:   cnt <= cnt - 1'b1;
                default: cnt <= cnt;
            endcase
        end
    end
endmodule
