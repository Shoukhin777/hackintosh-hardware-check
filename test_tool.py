import contextlib, io, json, tempfile, unittest
from pathlib import Path
import check as C
import parts as P
import tool


def verdict(cpu, *devices, laptop=None):
    lines = ['CPU: ' + cpu] + ([f'Laptop: {laptop}'] if laptop else []) + list(devices)
    return C.check('\n'.join(lines))


RX580, UHD630, HD5500 = '[0300]: [1002:67df]', '[0300]: [8086:3e98]', '[0300]: [8086:1616]'


class Processors(unittest.TestCase):
    def test_generations(self):
        for name, gen, laptop in (('Intel(R) Core(TM) i5-5200U CPU @ 2.20GHz', 5, True), ('Intel Core i7-4770K', 4, False), ('Intel Core i5-1035G1', 10, True), ('Intel Core i7-10700', 10, False),
                                  ('11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz', 11, True), ('Intel Core i5-11600K', 11, False), ('12th Gen Intel(R) Core(TM) i5-1240P', 12, True), ('Intel Core i9-14900K', 14, False), ('AMD Ryzen 5 5600X 6-Core Processor', 'amd', False), ('AMD Ryzen 7 7840HS', 'amd', True)):
            part, g, lap = C.processor(name)
            self.assertEqual((g, lap), (gen, laptop), name)

    def test_states(self):
        self.assertEqual(C.processor('Intel Core i3-3220')[0].last, 12)
        self.assertEqual(C.processor('Intel Core i5-1240P')[0].state, P.NO)
        self.assertEqual(C.processor('Intel Core i5-12400F')[0].state, P.STEPS)
        self.assertEqual(C.processor('Intel Core i7-5820K')[0].state, P.ASK)
        self.assertEqual(C.processor('Intel(R) Core(TM) Ultra 7 155H')[0].state, P.NO)
        self.assertEqual(C.processor('Intel(R) Celeron(R) N4020')[0].state, P.STEPS)
        self.assertEqual(C.processor('')[0].state, P.ASK)


class Verdicts(unittest.TestCase):
    def test_desktop(self):
        parts, s = verdict('Intel Core i5-10400', UHD630.replace('3e98', '9bc8'), RX580)
        self.assertEqual((s['last'], s['smbios']), (26, ['iMac20,1', 'MacPro7,1']))

    def test_graphics_limit(self):
        _, s = verdict('Intel Core i5-5200U', HD5500)
        self.assertEqual((s['last'], s['smbios']), (12, ['MacBookPro12,1']))
        self.assertIn('graphics', s['reason'])

    def test_processor_limit(self):
        _, s = verdict('Intel Core i7-3770', RX580)
        self.assertEqual((s['last'], s['smbios']), (12, ['MacPro6,1']))
        self.assertIn('processor', s['reason'])

    def test_kaby_lake_laptop(self):
        _, s = verdict('Intel Core i7-7500U', '[0300]: [8086:5916]', '[0302]: [10de:134d]')
        self.assertEqual((s['last'], s['smbios']), (15, ['MacBookPro15,2']))

    def test_second_card_in_a_laptop_is_useless(self):
        parts, s = verdict('Intel Core i7-9750H', '[0300]: [8086:3e9b]', '[0300]: [1002:67df]', '[0300]: [10de:1f91]')
        self.assertEqual([p.state for p in parts if p.kind == 'Graphics'], [P.OK, P.NO, P.NO])
        self.assertEqual(s['last'], 26)

    def test_rtx_only(self):
        _, s = verdict('Intel Core i5-10400F', '[0300]: [10de:2504]')
        self.assertIsNone(s['last'])

    def test_same_name_other_chip(self):
        self.assertEqual(C.graphics(0x1002, 0x6FDF, False).state, P.NO)
        self.assertEqual(C.graphics(0x1002, 0x67DF, False).state, P.OK)

    def test_every_tahoe_model_is_supported(self):
        for gen in list(P.INTEL) + ['amd', 'small', 11, 13]:
            for laptop in (False, True):
                for name in C.smbios(gen, laptop, 26, 'i5-1035G4' if laptop and gen == 10 else ''):
                    self.assertIn(name, P.TAHOE_SMBIOS)

    def test_every_limit_has_a_model(self):
        for rows, ven in ((P.AMD, 0x1002), (P.INTEL_GPU, 0x8086)):
            for found, *_ in rows:
                for cpu in ('Intel Core i3-2120', 'Intel Core i5-4570', 'Intel Core i5-10400', 'AMD Ryzen 5 3600', 'Intel Core i7-8550U'):
                    _, s = verdict(cpu, f'[0300]: [{ven:04x}:{min(found):04x}]')
                    self.assertTrue(s['smbios'] or not s['last'])

    def test_no_id_twice(self):
        for rows in (P.AMD, P.INTEL_GPU):
            seen = [i for found, *_ in rows for i in found]
            self.assertEqual(len(seen), len(set(seen)))


class Lists(unittest.TestCase):
    def test_windows_lines(self):
        cpu, laptop, devices = C.read_list('CPU: Intel(R) Core(TM) i5-9400F\nLaptop: no\nVEN_1002&DEV_67DF&CC_0300\nPCI\\VEN_8086&DEV_15BC&REV_10 Intel(R) Ethernet Connection (7) I219-V')
        self.assertEqual((laptop, devices), (False, [(0x0300, 0x1002, 0x67DF), (0x0200, 0x8086, 0x15BC)]))

    def test_lspci_lines(self):
        text = '00:02.0 VGA compatible controller [0300]: Intel Corporation HD Graphics 5500 [8086:1616] (rev 09)\n03:00.0 Network controller [0280]: MEDIATEK Corp. Device [14c3:7925]'
        self.assertEqual(C.read_list(text)[2], [(0x0300, 0x8086, 0x1616), (0x0280, 0x14C3, 0x7925)])

    def test_linux_scan(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / 'proc').mkdir()
            (root / 'proc/cpuinfo').write_text('processor : 0\nmodel name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz\n')
            (root / 'sys/class/dmi/id').mkdir(parents=True)
            (root / 'sys/class/dmi/id/chassis_type').write_text('10\n')
            d = root / 'sys/bus/pci/devices/0000-00-02.0'
            d.mkdir(parents=True)
            for n, v in (('class', '0x030000'), ('vendor', '0x8086'), ('device', '0x5917')):
                (d / n).write_text(v + '\n')
            parts, s = C.check(tool.scan_linux(root))
        self.assertEqual((s['laptop'], s['last']), (True, 15))

    def run_tool(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = tool.main(list(a))
        return code, out.getvalue()

    def test_command(self):
        code, text = self.run_tool('check', 'example.txt')
        self.assertEqual(code, 0)
        self.assertIn('macOS 26 Tahoe', text)
        self.assertEqual(json.loads(self.run_tool('check', 'example.txt', '--json')[1])['summary']['last'], 26)

    def test_bad_input(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, 'x.txt')
            p.write_text('hello')
            for f in (p, Path(t, 'missing.txt')):
                with self.assertRaises(SystemExit):
                    tool.main(['check', str(f)])


if __name__ == '__main__':
    unittest.main()
