#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Standalone Unicorn x86 arithmetic checks; no VirtualBox runtime dependency."""

import unittest

import unicorn;
from unicorn import x86_const;


class IemUnicornTest(unittest.TestCase):
    """Check identical unsigned wraparound semantics in three guest modes."""

    def testWraparound(self):
        """Check accumulator, instruction pointer and defined arithmetic flags."""
        self.assertTrue(unicorn.uc_arch_supported(unicorn.UC_ARCH_X86));
        aCases = (
            (unicorn.UC_MODE_16, x86_const.UC_X86_REG_AX, x86_const.UC_X86_REG_IP,
             bytes.fromhex("b8 ff ff 83 c0 01")),
            (unicorn.UC_MODE_32, x86_const.UC_X86_REG_EAX, x86_const.UC_X86_REG_EIP,
             bytes.fromhex("b8 ff ff ff ff 83 c0 01")),
            (unicorn.UC_MODE_64, x86_const.UC_X86_REG_RAX, x86_const.UC_X86_REG_RIP,
             bytes.fromhex("48 b8 ff ff ff ff ff ff ff ff 48 83 c0 01")),
        );
        uPc = 0x1000;
        fArithmetic = 0x8d5;  # OF, SF, ZF, AF, PF, CF.
        for fMode, iReg, iPc, abCode in aCases:
            with self.subTest(mode=fMode):
                oUc = unicorn.Uc(unicorn.UC_ARCH_X86, fMode);
                oUc.mem_map(uPc, 0x1000);
                oUc.mem_write(uPc, abCode);
                oUc.reg_write(x86_const.UC_X86_REG_EFLAGS, 2);
                oUc.emu_start(uPc, uPc + len(abCode), count=2);
                self.assertEqual(oUc.reg_read(iReg), 0);
                self.assertEqual(oUc.reg_read(iPc), uPc + len(abCode));
                self.assertEqual(oUc.reg_read(x86_const.UC_X86_REG_EFLAGS) & fArithmetic, 0x55);


if __name__ == "__main__":
    unittest.main();
