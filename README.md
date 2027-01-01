# Hackintosh Hardware Check

Will this PC run macOS? Reads the parts of a PC and says for each one whether it works, up to which macOS version, and which driver it needs.

**Created and owned by Shoukhin.** Python 3.10 or later, standard library only. Part of the [Hackintosh Guide](https://github.com/Shoukhin777/hackintosh-guide).

## Use it

On Linux or Windows, let it read the parts of the PC. The list holds chip numbers only, no serial numbers.

    python tool.py scan
    python tool.py check hardware.txt

For a PC that you do not have at hand, write the list yourself. [example.txt](example.txt) shows the format. The output of `lspci -nn` and device IDs from the Windows Device Manager work too.

## Example

    $ python tool.py check example.txt

    Processor: Intel(R) Core(TM) i5-10400 CPU @ 2.90GHz
        works, up to macOS 26 Tahoe
        Comet Lake.
    Graphics: Intel UHD 630 / Iris 655 [8086:9BC8]
        works, up to macOS 26 Tahoe
        Set the right ig-platform-id. See hackintosh-graphics-helper.
    Graphics: Radeon RX 6600 / 6600 XT [1002:73FF]
        works, up to macOS 26 Tahoe
        Most of these cards need the boot argument agdpmod=pikera.
    Network: Realtek 2.5 / 5 Gigabit [10EC:8125]
        works, up to macOS 26 Tahoe
        Add: RTL812xLucy or LucyRTL8125Ethernet
    Wi-Fi: Intel Wi-Fi [8086:2723]
        works with extra steps, up to macOS 26 Tahoe
        Use the build made for your macOS version. macOS 26 has builds only in forks of the project. AirDrop works only in part, or not at all.
        Add: AirportItlwm or itlwm
    Sound: Onboard sound [8086:A3F0]
        works with extra steps, up to macOS 26 Tahoe
        AppleALC with the right layout up to macOS 15. macOS 26 has no driver for the sound jacks; a USB, HDMI or DisplayPort output is the simple way.
        Add: AppleALC up to 15

    Newest macOS with working graphics: macOS 26 Tahoe. The newest macOS for Intel computers.
    Model name (SMBIOS) to start with: iMac20,1 or MacPro7,1
    Drivers (kexts): Lilu; VirtualSMC; WhateverGreen; RTL812xLucy or LucyRTL8125Ethernet; AirportItlwm or itlwm; AppleALC up to 15

`--json` gives the same as data. The exit code is 0 if some macOS version works with graphics, and 1 if not.

## Where the facts are from

[parts.py](parts.py) holds all of them in one readable table, checked on 1 January 2027 against the OpenCore Install Guide and GPU Buyers Guide by Dortania, the Intel graphics manual of WhateverGreen, and the chip lists inside the network drivers. To add a part, add one line there.

## Limits

It knows the parts in parts.py and says "not sure" about all others. High-end desktop and server processors are not judged. It looks at chip numbers, so it cannot see a bad BIOS or how a laptop is wired.

Apple allows macOS only on its own computers. Read the [notes about the license](https://github.com/Shoukhin777/hackintosh-guide/blob/main/docs/01-before-you-start.md#is-it-allowed) first.

## Tests

    python -m unittest -v

The tests run on Linux and Windows with Python 3.10 and 3.13.

## License

MIT. Apple, Mac and macOS are trademarks of Apple Inc. This project has nothing to do with Apple.
