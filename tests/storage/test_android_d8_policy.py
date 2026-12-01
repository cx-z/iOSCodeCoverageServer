"""D8 generated classes cannot evade original interface/probe identity checks."""

import unittest
from ioscoverage.storage.android_d8_policy import generated_origin,validate_generated


class AndroidD8PolicyTests(unittest.TestCase):
    def test_observed_fixed_and_external_suffixes_require_original(self):
        for name in ('p/A$-CC','p/A-IA','p/A$$ExternalSynthetic$Condy0'):
            self.assertEqual(generated_origin(name,{'p/A'}),'p/A')
            with self.assertRaises(ValueError):generated_origin(name,{'q/A'})
        with self.assertRaises(ValueError):generated_origin('p/A$Unrecognized',{'p/A'})

    def test_companion_requires_interface_and_exact_original_probe_binding(self):
        expected = (123,'p/A',4)
        detail = dict(flags=0x1011,probe_binding=expected,probe_code=b'actual')
        validate_generated('p/A$-CC',detail,0x201,expected)
        for flags,binding in ((1,expected),(0x201,(124,'p/A',4)),(0x201,(123,'q/A',4)),(0x201,(123,'p/A',5))):
            with self.assertRaises(ValueError):
                validate_generated('p/A$-CC',dict(detail,probe_binding=binding),flags,expected)
        with self.assertRaises(ValueError):validate_generated('p/A-IA',detail,1,expected)
        with self.assertRaises(ValueError):validate_generated('p/A$$ExternalSynthetic0',dict(detail,flags=1),1,expected)


if __name__ == '__main__':unittest.main()
