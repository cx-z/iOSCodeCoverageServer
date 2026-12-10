"""Class raw must be durable before completion and dependent publication."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ioscoverage.storage import android_raw as codec
from ioscoverage.analysis.android import publication


class AndroidRawClassPublicationTests(unittest.TestCase):
    """Exercise actual codec/publication seams, preserving inputs and old success."""

    def test_faults_before_and_after_rename_preserve_previous_success_then_replay(self):
        """Private failure cannot replace success; a completed rename is revalidated."""
        contributor=dict(class_name='p/A',class_id='123',class_sha256='a'*64,
            smap_sha256='b'*64,method='f()V',original_line=1,covered=1,missed=0)
        raw=dict(schema_version=1,coverage_engine='jacoco',lines=[dict(source_root_id='main',
            path='A.java',line=1,state='covered',covered=1,missed=0,contributors=[contributor])])
        inputs=dict(independent_format='android-independent-raw/1',raw_storage=getattr(self,'raw_storage',codec.CLASS_FORMAT))
        for boundary in ('class_table','logical','raw_fsync','completion','staging_fsync','rename','ancestor_fsync'):
            with self.subTest(boundary=boundary),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);stage=root/'stage';stage.mkdir();final=root/'published'
                source=root/'payload.exec';source.write_bytes(b'accepted immutable input')
                previous=root/'old-success';previous.mkdir();(previous/'complete.json').write_bytes(b'old completion')
                old=publication.file_identity(previous/'complete.json')
                if boundary in ('class_table','logical','raw_fsync'):
                    target={'class_table':'_classes','logical':'_logical','raw_fsync':'os.fsync'}[boundary]
                    with patch('ioscoverage.storage.android_raw.'+target,side_effect=OSError('injected')):
                        with self.assertRaises(OSError):codec.write(stage/'line-evidence.json',inputs,raw)
                    self.assertFalse(final.exists())
                else:
                    codec.write(stage/'line-evidence.json',inputs,raw)
                    target={'completion':'write','staging_fsync':'sync','rename':'os.rename','ancestor_fsync':'sync'}[boundary]
                    original=publication.sync
                    def interrupted(path):
                        if boundary!='ancestor_fsync' or path==final.parent:raise OSError('injected')
                        return original(path)
                    with patch('ioscoverage.analysis.android.publication.'+target,
                            side_effect=interrupted if target=='sync' else OSError('injected')):
                        with self.assertRaises(OSError):publication.publish(stage,final,'cycle_input_set_sha256','c'*64)
                    self.assertEqual(final.exists(),boundary=='ancestor_fsync')
                self.assertEqual(publication.file_identity(previous/'complete.json'),old)
                self.assertEqual(source.read_bytes(),b'accepted immutable input')
                if not final.exists():
                    # Failed private staging is never adopted or rewritten as a success.
                    retry=root/'retry';retry.mkdir();codec.write(retry/'line-evidence.json',inputs,raw)
                    publication.publish(retry,final,'cycle_input_set_sha256','c'*64)
                complete=json.loads((final/'complete.json').read_bytes())
                self.assertEqual(codec.load(final/'line-evidence.json',inputs,
                    expected=complete['outputs']['line-evidence.json']),raw)
                publication.sync_result(final)
                self.assertEqual(publication.file_identity(previous/'complete.json'),old)
