#!/usr/bin/env python3
"""Will this PC run macOS? Lists each part, whether it works, up to which macOS, and what it needs."""
import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path
import check as C
import parts as P


def scan_linux(root='/'):
    out, base = [], Path(root)
    for line in (base / 'proc/cpuinfo').read_text().splitlines():
        if line.startswith('model name'):
            out.append('CPU: ' + line.split(':', 1)[1].strip())
            break
    kind = base / 'sys/class/dmi/id/chassis_type'
    if kind.exists():
        out.append('Laptop: ' + ('yes' if kind.read_text().strip() in ('8', '9', '10', '14', '30', '31', '32') else 'no'))
    for dev in sorted((base / 'sys/bus/pci/devices').iterdir()):
        cls, ven, num = ((dev / f).read_text().strip()[2:] for f in ('class', 'vendor', 'device'))
        out.append(f'[{cls[:4]}]: [{ven}:{num}]')
    return '\n'.join(out) + '\n'


WINDOWS = ("'CPU: ' + (Get-CimInstance Win32_Processor | Select-Object -First 1).Name;"
           "$t = (Get-CimInstance Win32_SystemEnclosure).ChassisTypes; 'Laptop: ' + $(if ($t | Where-Object { $_ -in 8,9,10,14,30,31,32 }) { 'yes' } else { 'no' });"
           "Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -like 'PCI\\VEN*' } | ForEach-Object { $c = ($_.HardwareID | Where-Object { $_ -match 'CC_' } | Select-Object -First 1); if ($c) { $c.Replace('PCI\\','') } }")


def scan():
    if platform.system() == 'Linux':
        return scan_linux()
    if platform.system() == 'Windows':
        return subprocess.run(['powershell', '-NoProfile', '-Command', WINDOWS], capture_output=True, text=True, check=True).stdout
    sys.exit('Scanning works on Linux and Windows. On another system, write the list by hand. See example.txt.')


def version(v):
    return f'macOS {v:g} {P.NAMES[v]}' if v else '-'


def report(parts, s):
    lines = []
    for p in parts:
        lines.append(f'{p.kind}: {p.name}')
        lines.append(f'    {p.state}' + (f', up to {version(p.last)}' if p.last else ''))
        lines += [f'    {p.note}'] if p.note else []
        lines += [f'    Add: {p.add}'] if p.add else []
    lines.append('')
    if s['last']:
        lines.append(f'Newest macOS with working graphics: {version(s["last"])}. {s["reason"]}')
        if s['smbios']:
            lines.append('Model name (SMBIOS) to start with: ' + ' or '.join(s['smbios']))
        lines.append('Drivers (kexts): ' + '; '.join(dict.fromkeys(s['add'])))
    else:
        lines.append('Not a candidate, or not enough information. ' + s['reason'])
    return '\n'.join(lines)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__)
    sub = a.add_subparsers(dest='do', required=True)
    x = sub.add_parser('scan', help='read the parts of this computer and save them as a list')
    x.add_argument('-o', '--output', default='hardware.txt')
    x = sub.add_parser('check', help='check a list')
    x.add_argument('file')
    x.add_argument('--json', action='store_true')
    o = a.parse_args(argv)
    if o.do == 'scan':
        text = scan()
        Path(o.output).write_text(text, encoding='utf-8')
        print(f'{o.output}: {len(text.splitlines())} lines. It holds part numbers only, no serial numbers.')
        return 0
    try:
        text = Path(o.file).read_text(encoding='utf-8-sig', errors='replace')
    except OSError as e:
        sys.exit(f'Cannot read {o.file}: {e.strerror}')
    parts, summary = C.check(text)
    if len(parts) == 1 and parts[0].state == P.ASK:
        sys.exit(f'{o.file} holds no processor or device that this tool can read. See example.txt for the format.')
    print(json.dumps({'parts': [p._asdict() for p in parts], 'summary': summary}, indent=2) if o.json else report(parts, summary))
    return 0 if summary['last'] else 1


if __name__ == '__main__':
    sys.exit(main())
