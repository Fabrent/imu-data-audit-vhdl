library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity tb is end;
architecture test of tb is
  signal clk, miso, reset, sck, cs, mosi, tx : std_logic := '0';
  constant cycle : time := 10 ns;
  constant uart_bit : time := 104*cycle;
  type bytes is array(natural range <>) of natural;
  constant regs : bytes := (40,41,42,43,44,45,34,35,36,37,38,39,32,33);
  constant init : bytes := (16#10A0#,16#11A0#,16#1240#,16#148B#,16#1530#,16#1700#);
begin
  clk <= not clk after cycle/2;
  reset <= '1', '0' after 3*cycle;
  dut: entity work.imu_stream port map(clk,reset,miso,sck,cs,mosi,tx);
  process
    variable cmd : unsigned(15 downto 0);
    variable reply : unsigned(7 downto 0);
  begin
    for i in 0 to 33 loop
      wait until falling_edge(cs);
      assert sck='1' severity failure;
      for b in 15 downto 0 loop
        wait until falling_edge(sck);
        if b=7 then reply := cmd(15 downto 8); end if;
        if b<8 then miso <= reply(b); end if;
        wait until rising_edge(sck); cmd(b) := mosi;
      end loop;
      wait until rising_edge(cs);
      if i<6 then assert cmd=init(i) severity failure;
      else assert cmd=(128+regs((i-6) mod 14))*256 severity failure; end if;
    end loop;
    wait;
  end process;
  process
    variable value : unsigned(7 downto 0);
    variable expected : natural;
  begin
    for frame in 0 to 1 loop
      for i in 0 to 17 loop
        wait until falling_edge(tx); wait for uart_bit/2;
        assert tx='0' severity failure;
        for b in 0 to 7 loop wait for uart_bit; value(b) := tx; end loop;
        wait for uart_bit; assert tx='1' severity failure;
        case i is
          when 0 => expected := 165;
          when 1 => expected := 90;
          when 2 => expected := frame;
          when 3 => expected := 0;
          when others => expected := 128+regs(i-4);
        end case;
        assert value=expected report "Unexpected byte " & integer'image(i) severity failure;
      end loop;
    end loop;
    report "PASS: two frames, 34 SPI transactions, 36 UART bytes";
    std.env.finish;
  end process;
  process begin wait for 3 ms; assert false report "Timeout" severity failure; end process;
end;
