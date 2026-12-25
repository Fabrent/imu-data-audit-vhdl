-- Independent bench implementation. Mode 3, 12 MHz input, 100 kHz SCK.
-- Wire format (new): A5 5A, uint16 tick, ax ay az gx gy gz temp, all LE.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity imu_stream is
  generic (half_period : positive := 60; uart_div : positive := 104;
           frame_cycles : positive := 120000);
  port (clk, reset, miso : in std_logic;
        sck, cs_n, mosi, tx : out std_logic);
end;

architecture rtl of imu_stream is
  subtype byte_t is std_logic_vector(7 downto 0);
  type packet_t is array(0 to 17) of byte_t;
  type table_t is array(natural range <>) of std_logic_vector(15 downto 0);
  -- Register values from the experimental setup. Read temperature last.
  constant commands : table_t(0 to 19) := (
    x"10A0", x"11A0", x"1240", x"148B", x"1530", x"1700",
    x"A800", x"A900", x"AA00", x"AB00", x"AC00", x"AD00",
    x"A200", x"A300", x"A400", x"A500", x"A600", x"A700",
    x"A000", x"A100");
  type state_t is (idle, start_word, falling, rising, finish);
  signal state : state_t := idle;
  signal divider : natural range 0 to half_period-1 := 0;
  signal period : natural range 0 to frame_cycles-1 := 0;
  signal index : natural range 0 to 19 := 0;
  signal pos : natural range 0 to 15 := 15;
  signal rx : byte_t;
  signal buffer_in, packet : packet_t;
  signal tick : unsigned(15 downto 0) := (others => '0');
  signal ready : boolean := false;
  signal busy : boolean := false;
  signal baud : natural range 0 to uart_div-1 := 0;
  signal octet : natural range 0 to 17 := 0;
  signal bit_no : natural range 0 to 9 := 0;
begin
  assert frame_cycles > 20*35*half_period + 180*uart_div + 4
    report "Frame too short for configuration, capture and UART" severity failure;
  process(clk)
  begin
    if rising_edge(clk) then
      ready <= false;
      if reset='1' then
        state <= start_word; cs_n <= '1'; sck <= '1'; mosi <= '0';
        divider <= 0; period <= 0; index <= 0; tick <= (others => '0');
      else
        if period=frame_cycles-1 then
          period <= 0;
          assert state=idle severity failure;
          state <= start_word; index <= 6;
        else
          period <= period+1;
        end if;
        if divider=half_period-1 then
          divider <= 0;
          case state is
            when idle => null;
            when start_word =>
              cs_n <= '0'; pos <= 15; state <= falling;
            when falling =>
              sck <= '0'; mosi <= commands(index)(pos); state <= rising;
            when rising =>
              sck <= '1'; rx <= rx(6 downto 0) & miso;
              if pos=0 then state <= finish;
              else pos <= pos-1; state <= falling; end if;
            when finish =>
              cs_n <= '1';
              if index>=6 then buffer_in(index-2) <= rx; end if;
              if index=19 then
                packet <= buffer_in;
                packet(0) <= x"A5"; packet(1) <= x"5A";
                packet(2) <= std_logic_vector(tick(7 downto 0));
                packet(3) <= std_logic_vector(tick(15 downto 8));
                packet(17) <= rx;
                ready <= true; tick <= tick+1; state <= idle;
              else
                index <= index+1; state <= start_word;
              end if;
          end case;
        else divider <= divider+1;
        end if;
      end if;
    end if;
  end process;

  -- Hold each start, payload and stop bit for exactly uart_div clocks.
  process(clk)
  begin
    if rising_edge(clk) then
      if reset='1' then
        tx <= '1'; busy <= false; baud <= 0;
      elsif ready then
        assert not busy severity failure;
        busy <= true; tx <= '0'; octet <= 0; bit_no <= 0; baud <= 0;
      elsif busy then
        if baud=uart_div-1 then
          baud <= 0;
          case bit_no is
            when 0 to 7 => tx <= packet(octet)(bit_no); bit_no <= bit_no+1;
            when 8 => tx <= '1'; bit_no <= 9;
            when 9 =>
              if octet=17 then busy <= false;
              else octet <= octet+1; bit_no <= 0; tx <= '0'; end if;
          end case;
        else baud <= baud+1;
        end if;
      end if;
    end if;
  end process;
end;
