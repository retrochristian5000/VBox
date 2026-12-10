#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Standalone Unicorn x86 instruction and state checks; no VirtualBox runtime dependency."""

import unittest

import unicorn;
from unicorn import x86_const;


class IemUnicornTest(unittest.TestCase):
    """Check x86 instruction and CPU state semantics."""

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


    def testRegisterWidths(self):
        """Check architectural partial writes, not API-specific register writes."""
        oUc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64);
        uPc = 0x1000;
        # MOV AX, 0x1234; MOV EAX, 0x89abcdef.
        abCode = bytes.fromhex("66 b8 34 12 b8 ef cd ab 89");
        oUc.mem_map(uPc, 0x1000);
        oUc.mem_write(uPc, abCode);
        oUc.reg_write(x86_const.UC_X86_REG_RAX, 0x1122334455667788);
        oUc.emu_start(uPc, uPc + 4, count=1);
        self.assertEqual(oUc.reg_read(x86_const.UC_X86_REG_RAX), 0x1122334455661234);
        oUc.emu_start(uPc + 4, uPc + len(abCode), count=1);
        self.assertEqual(oUc.reg_read(x86_const.UC_X86_REG_RAX), 0x89abcdef);

    def testContextRestore(self):
        """Check that a CPU snapshot restores registers, PC and flags."""
        for fMode, iReg, iPc in (
            (unicorn.UC_MODE_16, x86_const.UC_X86_REG_AX, x86_const.UC_X86_REG_IP),
            (unicorn.UC_MODE_32, x86_const.UC_X86_REG_EAX, x86_const.UC_X86_REG_EIP),
            (unicorn.UC_MODE_64, x86_const.UC_X86_REG_RAX, x86_const.UC_X86_REG_RIP),
        ):
            with self.subTest(mode=fMode):
                oUc = unicorn.Uc(unicorn.UC_ARCH_X86, fMode);
                oUc.reg_write(iReg, 0x1234);
                oUc.reg_write(iPc, 0x1000);
                oUc.reg_write(x86_const.UC_X86_REG_EFLAGS, 0x203);
                oCtx = oUc.context_save();
                oUc.reg_write(iReg, 0x5678);
                oUc.reg_write(iPc, 0x2000);
                oUc.reg_write(x86_const.UC_X86_REG_EFLAGS, 2);
                oUc.context_restore(oCtx);
                self.assertEqual(oUc.reg_read(iReg), 0x1234);
                self.assertEqual(oUc.reg_read(iPc), 0x1000);
                self.assertEqual(oUc.reg_read(x86_const.UC_X86_REG_EFLAGS) & 0x203, 0x203);


if __name__ == "__main__":
    unittest.main();
