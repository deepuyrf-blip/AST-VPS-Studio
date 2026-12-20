import unittest,os,time,hashlib,json,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
from . import maintenance as m, monitor as w

class Checks(unittest.TestCase):
    def setUp(self):
        self.s=tempfile.TemporaryDirectory()
        self.addCleanup(self.s.cleanup)
        self.base=Path(self.s.name)
        for mod in (w,m):
            for key in ('STATE','PROJECTS'):
                t=patch.object(mod,key,self.base);t.start();self.addCleanup(t.stop)

    def test_cleanup(self):
        p=self.base/'test';ctrl=p/'control';ctrl.mkdir(parents=True)
        receipt=p/'delivery/receipts/testMaster.json';receipt.parent.mkdir(parents=True);receipt.touch()
        old=ctrl/'input-abcdefabcdef-p1-reel-1234567.part'
        protected=ctrl/'essential.part'
        for f in (old,protected):f.touch();os.utime(f,(1,1))
        live=dict(ts=time.time(),gpu=[dict(type='GPU',running=True)],render=dict(stage='delivered'))
        w.save(self.base/'live.json',live)
        m.clean();self.assertTrue(old.exists())
        live['gpu']=[];w.save(self.base/'live.json',live)
        with old.open():m.clean();self.assertTrue(old.exists())
        m.clean();self.assertFalse(old.exists());self.assertTrue(protected.exists())

    def test_recovery(self):
        row=dict(name='test',mode='final',stage='rendering',rev='a'*16,total=100,workflow=True)
        p=self.base/'test/qa/renders'/row['rev']/'final/F0010-0020'
        p.mkdir(parents=True)
        clips={}
        for name in ('master.mp4','telegram.mp4'):
            (p/name).write_bytes(b'clip')
            clips[name]=dict(sha256=hashlib.sha256(b'clip').hexdigest())
        w.save(p/'verified.json',dict(span=[10,21],clips=clips))
        w.recovery(row);w.recovery(row)
        self.assertEqual(row['missing'],[[1,9],[21,100]])
        (p/'master.mp4').write_bytes(b'bad')
        with self.assertRaises(ValueError):w.recovery(row)

    def test_alert(self):
        with patch.object(w,'gpu',return_value=[]),patch.object(w,'progress',return_value={'stage':'preview'}),patch.object(w,'health') as health,patch.object(w,'notify',return_value=[]) as notify:
            for ok in [False,False,False,True,True]:
                health.return_value={'test':[ok,'']}
                w.tick({'BOT_USERS':{1,2}})
            self.assertEqual(notify.call_count,2)
            self.assertIn('recovered',notify.call_args.args[1])

    def test_eta(self):
        self.assertEqual(w.eta(20,100,[(time.time()-10,10),(time.time(),10)]),80)
        self.assertIsNone(w.eta(20,100,[]))

if __name__=='__main__':unittest.main()
