"""What macOS can do with common PC parts. Facts only, checked on 1 January 2027.

Sources: Dortania OpenCore Install Guide and GPU Buyers Guide, WhateverGreen's Intel graphics manual,
and the match lists inside the IntelMausi, RealtekRTL8111, RTL812xLucy, AppleIGC, AtherosE2200Ethernet,
itlwm and AppleBCMWLANCompanion drivers. Versions: 15 is Sequoia, 26 is Tahoe, the last macOS for Intel PCs.
"""
NAMES = {10.13: 'High Sierra', 10.14: 'Mojave', 10.15: 'Catalina', 11: 'Big Sur', 12: 'Monterey', 13: 'Ventura', 14: 'Sonoma', 15: 'Sequoia', 26: 'Tahoe'}
LAST = 26

# generation: (name, last macOS with the official guide, note)
INTEL = {
    2: ('Sandy Bridge', 12, 'No AVX2, which macOS 13 and later need.'),
    3: ('Ivy Bridge', 12, 'No AVX2, which macOS 13 and later need.'),
    4: ('Haswell', 26, ''), 5: ('Broadwell', 26, ''), 6: ('Skylake', 26, ''), 7: ('Kaby Lake', 26, ''),
    8: ('Coffee Lake', 26, ''), 9: ('Coffee Lake Refresh', 26, ''), 10: ('Comet Lake', 26, ''),
}
# the models Apple itself lists for macOS 26
TAHOE_SMBIOS = ('iMac20,1', 'iMac20,2', 'MacPro7,1', 'MacBookPro16,1', 'MacBookPro16,2', 'MacBookPro16,4')

OK, STEPS, NO, ASK = 'works', 'works with extra steps', 'does not work', 'not sure'


def rng(a, b):
    return range(int(a, 16), int(b, 16) + 1)


def ids(text):
    return {int(x, 16) for x in text.split()}


NAVI = 'Most of these cards need the boot argument agdpmod=pikera.'
# AMD: ids, name, state, last macOS, note
AMD = [
    (ids('73FF 73E3'), 'Radeon RX 6600 / 6600 XT', OK, 26, NAVI),
    (ids('73EF'), 'Radeon RX 6650 XT', STEPS, 26, 'Give it the device ID of the RX 6600 XT. ' + NAVI),
    (ids('73BF 73A3'), 'Radeon RX 6800 / 6800 XT / 6900 XT', OK, 26, NAVI),
    (ids('73AF 73A5'), 'Radeon RX 6900 XT (XTXH) / 6950 XT', STEPS, 26, 'Give it the device ID of the RX 6900 XT. ' + NAVI),
    (ids('731F 7312'), 'Radeon RX 5600 XT / 5700 / 5700 XT', OK, 26, NAVI),
    (ids('7340 7341'), 'Radeon RX 5300 / 5500 XT', OK, 26, NAVI),
    (ids('66AF 66A1'), 'Radeon VII', OK, 26, ''),
    (ids('687F 6861 6863 6868'), 'Radeon RX Vega 56 / 64', OK, 26, 'XFX cards are known for trouble.'),
    (ids('67DF 67C4 67C7'), 'Radeon RX 470 to 590', OK, 26, 'Needs a processor with AVX2 from macOS 13.'),
    (ids('67EF 67FF 67E3'), 'Radeon RX 460 / 560 / 550 (Baffin)', OK, 26, 'Needs a processor with AVX2 from macOS 13.'),
    (ids('699F 6987 6995 6985 6981'), 'Radeon RX 550 / 540 (Lexa)', STEPS, 26, 'Give it the device ID of a Baffin RX 550.'),
    (ids('6FDF'), 'Radeon RX 580 2048SP / 590 GME', NO, None, 'Same name as a good card, different chip.'),
    (ids('73DF'), 'Radeon RX 6700 / 6700 XT / 6750 XT', STEPS, 26, 'No Apple driver. The community driver NootRX is needed. Do not buy this card for macOS.'),
    (ids('743F 7422 7421'), 'Radeon RX 6400 / 6500 XT', NO, None, 'No driver exists.'),
    (ids('744C 747E 7480 7483 7448 745E 7470'), 'Radeon RX 7000 series', NO, None, 'No driver exists.'),
    (ids('7550 7551 7590'), 'Radeon RX 9000 series', NO, None, 'No driver exists.'),
    (ids('15DD 15D8 1636 164C 1638 15E7'), 'Radeon Vega graphics inside a Ryzen', STEPS, 26, 'No Apple driver. The community driver NootedRed is needed.'),
    (ids('164E 15BF 15C8 1900 1901 150E 1681 1506'), 'Radeon graphics inside a newer Ryzen', NO, None, 'No driver exists.'),
]
IGPU = 'Set the right ig-platform-id. See hackintosh-graphics-helper.'
# Intel graphics: ids, name, state, last macOS, note
INTEL_GPU = [
    (ids('0102 0106 0116 0126 0112 0122'), 'Intel HD 2000 / 3000', OK, 10.13, IGPU),
    (ids('0152 0156'), 'Intel HD 2500', NO, None, 'It cannot run a display in macOS.'),
    (ids('0162 0166 016A'), 'Intel HD 4000', OK, 11, IGPU),
    (ids('0412 0A26 0A2E 0D22 0D26 041A'), 'Intel HD 4600 / 5000 / Iris 5100', OK, 12, IGPU),
    (ids('0416 041E 0A16 0A1E'), 'Intel HD 4200 / 4400 / laptop HD 4600', STEPS, 12, 'Give it the device ID 0412 of the desktop HD 4600. ' + IGPU),
    (ids('1606 160E 1616 161E 1626 1622 1612 162B 162A'), 'Intel HD 5500 / 6000 (Broadwell)', OK, 12, IGPU),
    (ids('1902 1906 190B'), 'Intel HD 510', ASK, None, 'The sources disagree about this small chip. Plan with an AMD card.'),
    (ids('1912 1916 191B 191D 191E 1926 1927 1932 193B 193A 193D'), 'Intel HD 520 / 530 (Skylake)', STEPS, 15, 'Built in up to macOS 12. For 13 to 15 it has to pose as Kaby Lake graphics. macOS 26 is not confirmed.'),
    (ids('5902 5906 590B'), 'Intel HD 610', NO, None, 'The smallest Kaby Lake graphics have no driver.'),
    (ids('5912 5916 591B 591C 591D 591E 5926 5927 5923 87C0'), 'Intel HD 620 / 630 (Kaby Lake)', OK, 15, IGPU + ' macOS 26 is not confirmed for this generation.'),
    (ids('5917'), 'Intel UHD 620 (8th generation laptop)', STEPS, 15, 'Give it the device ID 5916. ' + IGPU + ' macOS 26 is not confirmed.'),
    (ids('3E90 3E93 3EA1 9BA8 9BA5 9BA4 9B21 9BAA 9BAB 9BAC'), 'Intel UHD 610', NO, None, 'The smallest graphics of this generation have no driver.'),
    (ids('3E91 3E92 3E98 3E9B 3EA5 3EA6 3E94 3E9A 3E96 3EA9 9BC8 9BC5 9BC4 9BC6'), 'Intel UHD 630 / Iris 655', OK, 26, IGPU),
    (ids('3EA0 9B41 9BCA 9BCC'), 'Intel UHD 620 (Whiskey and Comet Lake)', STEPS, 26, 'Give it the device ID 3E9B or 3EA5. ' + IGPU),
    (ids('8A56 8A58'), 'Intel UHD Graphics G1', NO, None, 'The smallest Ice Lake graphics have no driver.'),
    (ids('8A70 8A71 8A51 8A5C 8A5D 8A52 8A53 8A5A 8A5B'), 'Intel Iris Plus G4 / G7 (Ice Lake)', OK, 26, IGPU),
]
XE = [rng('4C80', '4C9F'), rng('9A40', '9AFF'), rng('4680', '46FF'), rng('A720', 'A7FF'), rng('7D40', '7DFF'), rng('5690', '56FF'), rng('E200', 'E2FF'), rng('6420', '64FF'), rng('B080', 'B0FF')]
KEPLER = [rng('0FC0', '0FFF'), rng('1000', '103F'), rng('1180', '11FF'), rng('1280', '12BF')]
WEB = [rng('1340', '13FF'), rng('1400', '147F'), rng('1600', '167F'), rng('17C0', '17FF'), rng('15F0', '15FF'), rng('1B00', '1DBF')]

# network: (vendor, ids, name, state, last macOS, driver to add, note)
NET = [
    (0x8086, ids('10EA 10EB 10EF 10F0 1502 1503 153A 153B 155A 1559 15A0 15A1 15A2 15A3 156F 1570 15B7 15B8 15D7 15D8 15E3 15D6 15BD 15BE 15BB 15BC 15DF 15E0 15E1 15E2 15B9 0D4E 0D4F 0D4C 0D4D 0D53 0D55 15FB 15FC 15F9 15FA 15F4 15F5 1A1E 1A1F 1A1C 1A1D 550A 550B 550C 550D'), 'Intel Gigabit (I217, I218, I219 and older)', OK, 26, 'IntelMausi', ''),
    (0x8086, ids('1539'), 'Intel I211', STEPS, 26, 'AppleIGB (macOS 12 and later) or SmallTreeIntel82576 (up to 11)', 'Can be unstable on some boards.'),
    (0x8086, ids('1533'), 'Intel I210', OK, 26, '', 'Built in.'),
    (0x8086, ids('15F3'), 'Intel I225-V', STEPS, 26, 'AppleIGC, or a device ID of 15F2 with VT-d on', ''),
    (0x8086, ids('15F2'), 'Intel I225-LM', OK, 26, '', 'Built in. From macOS 13 the driver needs VT-d.'),
    (0x8086, ids('125C 125B 125D'), 'Intel I226', STEPS, 26, 'AppleIGC', ''),
    (0x10EC, ids('8168 8161'), 'Realtek Gigabit', OK, 26, 'RealtekRTL8111', ''),
    (0x10EC, ids('8125 8126 3000 5000 8162'), 'Realtek 2.5 / 5 Gigabit', OK, 26, 'RTL812xLucy or LucyRTL8125Ethernet', ''),
    (0x10EC, ids('8136'), 'Realtek Fast Ethernet', STEPS, 26, 'RealtekRTL8100', 'An old driver. Not confirmed on macOS 26.'),
    (0x1969, ids('1090 1091 10A0 10A1 E091 E0A1 E0B1'), 'Atheros / Killer', OK, 26, 'AtherosE2200Ethernet', ''),
    (0x1D6A, ids('0001 D107 07B1 80B1 87B1 88B1 89B1 91B1 92B1 00C0 04C0'), 'Aquantia 10 Gigabit', OK, 26, '', 'Built in. It may need a firmware update first.'),
]
ITLWM = ids('08B1 08B2 08B3 08B4 095A 095B 3165 3166 24F3 24F4 24F5 24F6 24FB 24FD 2526 0060 0064 0260 0264 42A4 00A0 00A4 02A0 02A4 40A4 9DF0 A370 31DC 30DC 271C 271B 2723 2725 02F0 06F0 A0F0 34F0 3DF0 4DF0 43F0 7AF0 51F0 54F0 51F1 7E40')
BCM_COMPANION = ids('43BA 43A3')
BCM_NATIVE = ids('43A0 43B1 4331 4353 432B')
BAD_NVME = {(0x144D, 0xA808): ('Samsung NVMe (PM981, 970 EVO and 970 PRO share this ID)', STEPS, 'The PM981 can crash macOS even with NVMeFix. A 970 EVO Plus needs its newest firmware. Look at the label.'),
            (0x144D, 0xA809): ('Samsung NVMe (980 and PM991 share this ID)', STEPS, 'The PM991 can crash macOS even with NVMeFix. Look at the label.'),
            (0x1344, 0x5410): ('Micron 2200S', NO, 'Known for crashes. Use another drive for macOS.'),
            (0x8086, 0xF1A5): ('Intel 600p', STEPS, 'Starts, but causes many kinds of trouble.')}
