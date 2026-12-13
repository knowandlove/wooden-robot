import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).parent

class ZeroSetupTests(unittest.TestCase):
    def test_shell_syntax(self):
        for name in ('install-zero.sh','render-zero-service.sh'):
            subprocess.run(['bash','-n',str(ROOT/name)],check=True)

    def test_generated_head_service(self):
        result=subprocess.check_output(['bash',str(ROOT/'render-zero-service.sh'),
            'scoutbot','/home/scoutbot/wooden-robot/software/native-face',
            '/home/scoutbot/wooden-robot/software/native-face/face.local.json'],text=True)
        for value in ('User=scoutbot','StartLimitIntervalSec=0','RestartSec=10',
                      'PAMName=login','TTYPath=/dev/tty1','WantedBy=multi-user.target'):
            self.assertIn(value,result)
        self.assertNotIn('node ',result)
        self.assertNotIn('chromium',result)
        self.assertIn('/usr/bin/python3',result)
        bad=subprocess.run(['bash',str(ROOT/'render-zero-service.sh'),'root;bad','/tmp/app','/tmp/config'],capture_output=True)
        self.assertNotEqual(bad.returncode,0)

if __name__=='__main__': unittest.main()
