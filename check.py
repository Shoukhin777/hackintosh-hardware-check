"""Turns a hardware list into a verdict for each part."""
import re
from collections import namedtuple
import parts as P

Part = namedtuple('Part', 'kind name state last note add')
VENDORS = {0x8086: 'Intel', 0x1002: 'AMD', 0x10DE: 'NVIDIA', 0x10EC: 'Realtek', 0x14E4: 'Broadcom', 0x14C3: 'MediaTek', 0x168C: 'Qualcomm', 0x17CB: 'Qualcomm', 0x144D: 'Samsung', 0x1969: 'Atheros', 0x1D6A: 'Aquantia'}


def read_list(text):
    """Accepts the scan file, 'lspci -nn' output and Windows device lists. Returns (processor, laptop, devices)."""
    cpu, laptop, found = '', None, []
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r'(?:cpu|processor|model name)\s*:\s*(.+)', line, re.I)
        if m and not cpu and re.search(r'intel|amd|core|ryzen|xeon', m[1], re.I):
            cpu = ' '.join(m[1].split())
            continue
        m = re.match(r'laptop\s*:\s*(yes|no)', line, re.I)
        if m:
            laptop = m[1].lower() == 'yes'
            continue
        m = re.search(r'VEN_([0-9A-F]{4})&DEV_([0-9A-F]{4})(?:.*?CC_([0-9A-F]{4}))?', line, re.I)
        if m:
            found.append((int(m[3], 16) if m[3] else guess_class(line), int(m[1], 16), int(m[2], 16)))
            continue
        ids = re.search(r'\[([0-9a-f]{4}):([0-9a-f]{4})\]', line, re.I)
        cls = re.search(r'\[([0-9a-f]{4})\]', line, re.I)
        if ids:
            found.append((int(cls[1], 16) if cls else guess_class(line), int(ids[1], 16), int(ids[2], 16)))
    return cpu, laptop, list(dict.fromkeys(found))


def guess_class(line):
    for pattern, cls in ((r'wi-?fi|wireless|802\.11|WLAN', 0x0280), (r'ethernet|gbe|gigabit|network controller|lan\b', 0x0200), (r'graphics|radeon|geforce|display|vga|quadro', 0x0300),
                         (r'nvme|non-volatile|express controller', 0x0108), (r'raid|rst\b|vmd', 0x0104), (r'audio', 0x0403)):
        if re.search(pattern, line, re.I):
            return cls
    return 0


def processor(name):
    """Returns (part, generation, laptop or None, smbios pair)."""
    def out(state, last, note, gen=None, laptop=None):
        return Part('Processor', name or 'not in the list', state, last, note, ''), gen, laptop
    n = re.sub(r'\((?:R|TM)\)', '', name, flags=re.I)
    if not n:
        return out(P.ASK, None, 'Add a line such as "CPU: Intel Core i5-10400" to the list.')
    if re.search(r'\bi[79][- ](?:38[24]0|39[3-7]0|48[2-3]0K|49[36]0[KX]|5820|59[36]0|6[89][05]0[KX]|7[89]\d\dX|9[89]\d\dX|10[789]\d\dX|109\d0X)', n):
        return out(P.ASK, None, 'This is a high-end desktop platform. Many of them work, but each has its own rules. Look it up in the official guide.')
    m = re.search(r'\bi[3579][- ](\d{4,5})([A-Z]{0,2}\d?[A-Z]?)', n)
    if m:
        num, suffix = m[1], m[2].upper()
        gen = int(num[:2]) if len(num) == 5 or num[0] == '1' else int(num[0])
        laptop = bool(re.match(r'(U|H|HQ|HK|HX|Y|M|MQ|MX|QM|XM|P|G\d)', suffix)) and not suffix.startswith('HE')
        ice = gen == 10 and suffix.startswith('G')
        if gen in P.INTEL:
            title, last, note = P.INTEL[gen]
            if ice:
                title = 'Ice Lake'
            elif gen == 8 and suffix == 'U':
                title = 'Kaby Lake Refresh or Whiskey Lake'
            return out(P.OK, last, f'{title}. {note}'.strip(), gen, laptop)
        if gen == 11 and not laptop:
            return out(P.STEPS, 26, 'Rocket Lake. It has to pose as a Comet Lake processor, and its own graphics never work, so an AMD card is a must.', gen, False)
        if gen >= 11 and laptop:
            return out(P.NO, None, 'The graphics in these laptop processors have no macOS driver, so there is no usable picture.', gen, True)
        if gen >= 12:
            return out(P.STEPS, 26, 'Newer than anything Apple used. It has to pose as a Comet Lake processor, an AMD card is a must, and the official guide does not cover it.', gen, False)
        return out(P.ASK, None, 'This generation is not in the table.', gen, laptop)
    if re.search(r'core\s+(?:ultra|[357]\b)', n, re.I):
        return out(P.NO, None, 'Too new. Nothing in the official guide covers it, and its graphics have no driver.')
    m = re.search(r'Ryzen\s+(?:Threadripper|\d)\s+(?:PRO\s+)?(\d{4})([A-Z0-9]*)', n, re.I)
    if m:
        laptop = bool(re.match(r'(U|H|HS|HX|C|E)\b', m[2], re.I))
        if laptop:
            return out(P.NO, None, 'AMD laptops are not covered by the official guide.', 'amd', True)
        return out(P.STEPS, 26, 'Needs the AMD kernel patches with the right core count. Virtual machines, Docker and some Adobe apps will not work.', 'amd', False)
    if re.search(r'Ryzen AI', n, re.I):
        return out(P.NO, None, 'AMD laptops are not covered by the official guide.', 'amd', True)
    if re.search(r'celeron|pentium|atom|\bN\d{2,4}\b', n, re.I):
        return out(P.STEPS, 26, 'The graphics in these processors never work. Only a desktop with an AMD card makes sense.', 'small', None)
    if re.search(r'xeon|i[79]-\d{4}X', n, re.I):
        return out(P.ASK, None, 'Many Xeon processors work, but each platform has its own rules. Look it up in the official guide.')
    return out(P.ASK, None, 'This processor is not in the table.')


def graphics(ven, dev, laptop):
    def out(name, state, last=None, note=''):
        return Part('Graphics', f'{name} [{ven:04X}:{dev:04X}]', state, last, note, '')
    if ven == 0x1002:
        for found, name, state, last, note in P.AMD:
            if dev in found:
                if laptop and 'inside' not in name:
                    return out(name, P.NO, None, 'In a laptop, a second graphics chip is wired in a way macOS cannot use. Turn it off.')
                return out(name, state, last, note)
        return out('AMD graphics', P.ASK, None, 'Not in the table. Look for the ID in the GPU Buyers Guide.')
    if ven == 0x10DE:
        if laptop:
            return out('NVIDIA graphics in a laptop', P.NO, None, 'Turn it off and use the Intel graphics.')
        if any(dev in r for r in P.KEPLER):
            return out('NVIDIA GeForce 600 / 700 (Kepler)', P.OK, 11, 'The last NVIDIA cards with an Apple driver. Some cards with these numbers hold another chip.')
        if any(dev in r for r in P.WEB):
            return out('NVIDIA GeForce 900 / 1000', P.STEPS, 10.13, 'Only with the old NVIDIA web driver, and only up to High Sierra.')
        if dev >= 0x1E00:
            return out('NVIDIA GeForce 16 / RTX', P.NO, None, 'No macOS driver was ever made.')
        return out('NVIDIA graphics', P.ASK, None, 'An old card that is not in the table.')
    if ven == 0x8086:
        for found, name, state, last, note in P.INTEL_GPU:
            if dev in found:
                return out(name, state, last, note)
        if any(dev in r for r in P.XE):
            return out('Intel UHD 700 / Iris Xe / Arc', P.NO, None, 'No macOS driver was ever made.')
        return out('Intel graphics', P.ASK, None, 'Not in the table.')
    return out(f'{VENDORS.get(ven, "Unknown")} graphics', P.ASK, None, 'Not in the table.')


def network(ven, dev, wifi):
    tag = f'[{ven:04X}:{dev:04X}]'
    if wifi:
        if ven == 0x8086 and dev in P.ITLWM:
            return Part('Wi-Fi', f'Intel Wi-Fi {tag}', P.STEPS, 26, 'Use the build made for your macOS version. macOS 26 has builds only in forks of the project. AirDrop works only in part, or not at all.', 'AirportItlwm or itlwm')
        if ven == 0x14E4 and dev in P.BCM_COMPANION:
            return Part('Wi-Fi', f'Broadcom BCM43602 / BCM4350 {tag}', P.STEPS, 26, 'Simple up to macOS 13. From 14, AppleBCMWLANCompanion is needed. It is a beta and works best with VT-d.', 'AirportBrcmFixup up to 13')
        if ven == 0x14E4 and dev in P.BCM_NATIVE:
            return Part('Wi-Fi', f'Broadcom Wi-Fi {tag}', P.STEPS, 26, 'Simple up to macOS 13. From 14 the system itself must be patched, which weakens its protection.', 'AirportBrcmFixup')
        return Part('Wi-Fi', f'{VENDORS.get(ven, "Unknown")} Wi-Fi {tag}', P.NO if ven in (0x10EC, 0x14C3, 0x168C, 0x17CB) else P.ASK, None, 'No driver for current macOS. Use a cable or change the card.' if ven != 0x8086 else 'Not in the table.', '')
    for v, found, name, state, last, add, note in P.NET:
        if v == ven and dev in found:
            return Part('Network', f'{name} {tag}', state, last, note, add)
    return Part('Network', f'{VENDORS.get(ven, "Unknown")} network {tag}', P.ASK, None, 'Not in the table.', '')


def check(text):
    """Returns (parts, summary dict)."""
    cpu, laptop, devices = read_list(text)
    first, gen, guess = processor(cpu)
    laptop = guess if laptop is None else laptop
    out = [first]
    for cls, ven, dev in devices:
        if cls in (0x0300, 0x0302, 0x0380):
            out.append(graphics(ven, dev, laptop))
        elif cls in (0x0200, 0x0280):
            out.append(network(ven, dev, cls == 0x0280))
        elif (ven, dev) in P.BAD_NVME:
            name, state, note = P.BAD_NVME[ven, dev]
            out.append(Part('Storage', f'{name} [{ven:04X}:{dev:04X}]', state, 26 if state != P.NO else None, note, 'NVMeFix'))
        elif cls == 0x0104:
            out.append(Part('Storage', f'RAID or Intel RST mode [{ven:04X}:{dev:04X}]', P.STEPS, 26, 'macOS cannot see drives in this mode. Switch to AHCI or plain NVMe in the BIOS. Back up first: a Windows that was set up in this mode may not start afterwards.', ''))
        elif cls == 0x0403 and ven != 0x1002 and ven != 0x10DE:
            out.append(Part('Sound', f'Onboard sound [{ven:04X}:{dev:04X}]', P.STEPS, 26, 'AppleALC with the right layout up to macOS 15. macOS 26 has no driver for the sound jacks; a USB, HDMI or DisplayPort output is the simple way.', 'AppleALC up to 15'))
    cards = [p for p in out if p.kind == 'Graphics']
    usable = [p for p in cards if p.last]
    summary = {'laptop': laptop, 'generation': gen, 'last': None, 'reason': '', 'smbios': [], 'add': []}
    if first.state == P.NO:
        summary['reason'] = first.note
    elif not cards:
        summary['reason'] = 'No graphics chip in the list, so nothing can be said.'
    elif not usable:
        summary['reason'] = 'No graphics chip in this computer has a working macOS driver.' if all(p.state == P.NO for p in cards) else 'The graphics chip is not in the table.'
    elif first.last:
        best = max(usable, key=lambda p: (p.last, p.state == P.OK))
        summary['last'] = min(first.last, best.last)
        summary['reason'] = f'Limited by the {"processor" if first.last < best.last else "graphics"}.' if summary['last'] < P.LAST else 'The newest macOS for Intel computers.'
        summary['smbios'] = smbios(gen, laptop, summary['last'], cpu)
        summary['add'] = ['Lilu', 'VirtualSMC', 'WhateverGreen'] + [p.add for p in out if p.add] + (['VoodooPS2 and a trackpad driver', 'SMCBatteryManager'] if laptop else [])
    return out, summary


def smbios(gen, laptop, last, cpu=''):
    """Model names to try. For macOS 26 only models that Apple still supports."""
    if last == 26:
        if gen in ('amd', 'small') or isinstance(gen, int) and gen >= 11:
            return ['MacPro7,1']
        if laptop:
            return ['MacBookPro16,2' if re.search(r'-10\d\dG', cpu) else 'MacBookPro16,1']
        return ['iMac20,2' if re.search(r'i9-10(?:850|900|910)', cpu) else 'iMac20,1', 'MacPro7,1']
    if gen in ('amd', 'small'):
        return ['MacPro7,1'] if last >= 10.15 else ['iMacPro1,1']
    if last == 12:
        if gen in (2, 3):
            return ['MacPro6,1'] if not laptop else ['MacBookPro11,4']
        return [('MacBookPro12,1' if gen == 5 else 'MacBookPro11,4') if laptop else 'iMac16,2']
    desktop, portable = {10.13: ('iMac12,2', 'MacBookPro8,1'), 11: ('iMac15,1', 'MacBookPro11,1'), 15: ('iMac19,1', 'MacBookPro15,2')}[last]
    return [portable if laptop else desktop]
