"""Check the Linux launcher's effective OpenSSH options without connecting."""

import asyncio
import io
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import magpie_tunnel


@unittest.skipUnless(shutil.which("ssh"), "OpenSSH required for ssh -G")
class TunnelOptions(unittest.TestCase):
    def test_compression_and_keepalive(self):
        connection = dict(host="example.invalid", user="test", local_port=0,
                          remote_port=3425, ssh_port=22)
        for arguments, expected in [([], "yes"), (["--no-compression"], "no")]:
            with (
                self.subTest(compression=expected),
                tempfile.TemporaryDirectory() as runtime,
                patch.dict("os.environ", XDG_RUNTIME_DIR=runtime),
                patch.object(magpie_tunnel, "load_connection", return_value=connection),
                patch.object(asyncio, "create_subprocess_exec", side_effect=OSError("test stop")) as launch,
                patch("sys.stdout", new_callable=io.StringIO),
            ):
                self.assertEqual(magpie_tunnel.main(arguments), 1)
                launch.assert_awaited_once()
                command, *args = launch.await_args.args
                result = subprocess.run([command, "-G", "-F", "/dev/null", *args],
                                        capture_output=True, text=True, check=True, timeout=3)
                options = dict(line.split(" ", 1) for line in result.stdout.splitlines())
                self.assertEqual(options["compression"], expected)
                self.assertEqual(options["serveraliveinterval"], "10")
                self.assertEqual(options["serveralivecountmax"], "9")


if __name__ == "__main__":
    unittest.main()
