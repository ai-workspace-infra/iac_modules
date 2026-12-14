import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import yaml

SCRIPT = pathlib.Path(__file__).with_name("generate.py")


class InventoryRoleRenderTest(unittest.TestCase):
    def render(self, role, account="950604983695"):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            spec = root / "role.yaml"
            spec.write_text(yaml.safe_dump({"global": {"account_id": account}, "s3_inventory_roles": [role]}))
            result = subprocess.run([sys.executable, str(SCRIPT), "render", "--resources", str(spec),
                                     "--workdir", str(root / "generated")], capture_output=True, text=True)
            output = root / "generated" / "generated_hosts.tf"
            return result, output.read_text() if output.exists() else ""

    def test_readonly_bucket_and_trust_are_explicit(self):
        role = {"name": "obs-inventory", "account_id": "950604983695",
                "principal_user": "finops-inventory", "bucket": "sit-victoria-archive"}
        result, rendered = self.render(role)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('arn:aws:s3:::sit-victoria-archive', rendered)
        self.assertIn('arn:aws:iam::950604983695:user/finops-inventory', rendered)
        self.assertIn('s3:ListBucket', rendered)
        self.assertNotIn('s3:Put', rendered)
        self.assertNotIn('s3:Delete', rendered)
        self.assertNotIn('s3:GetObject', rendered)

    def test_cross_account_trust_is_rejected(self):
        role = {"name": "obs-inventory", "account_id": "111111111111",
                "principal_user": "finops-inventory", "bucket": "sit-victoria-archive"}
        result, _ = self.render(role)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('invalid S3 inventory role declaration', result.stderr)


if __name__ == '__main__':
    unittest.main()
