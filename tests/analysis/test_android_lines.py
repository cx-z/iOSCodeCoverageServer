"""Instruction completeness, source-root identity and Kotlin inline controls."""

import base64
import json
import unittest
from ioscoverage.analysis.android.lines import normalize
from ioscoverage.analysis.android.smap import kotlin_map


class AndroidLineTests(unittest.TestCase):
    def setUp(self):
        self.classes = [dict(name=name,source_status="bound",source_root_id=root,source_path=path,
                             class_id=str(index),sha256="a"*64,module_id=":"+root)
                        for index,(name,root,path) in enumerate((('p/A','main','p/Source.kt'),('q/B','child','q/Source.kt')))]
        self.bundle = {
            'class-index.json':json.dumps(dict(classes=self.classes)).encode(),
            'source-index.json':json.dumps(dict(files=[dict(source_root_id=c['source_root_id'],path=c['source_path'],
                archive_path=c['source_path']) for c in self.classes])).encode(),
            'p/Source.kt':b'fun a() = 1\nfun b() = 2\n',
            'q/Source.kt':b'fun inline() = 3\n',
        }

    def metadata(self,smap=''):
        b64 = lambda s:base64.b64encode(s.encode()).decode()
        return 'p/A\t'+b64('Source.kt')+'\t'+b64(smap)+'\nq/B\t'+b64('Source.kt')+'\t\n'

    def rows(self,body):
        return 'class\tsource\tmethod\tline\tcovered\tmissed\n'+body

    def test_partial_across_methods_remains_red_and_roots_stay_distinct(self):
        rows = self.rows('p/A\tSource.kt\ta()I\t1\t3\t0\np/A\tSource.kt\tb()I\t1\t0\t2\nq/B\tSource.kt\tc()I\t1\t1\t0\n')
        result = normalize(self.bundle,rows,self.metadata(),{})
        by_root = {r['source_root_id']:r for r in result}
        self.assertEqual(by_root['main']['state'],'uncovered')
        self.assertEqual(by_root['child']['state'],'covered')
        self.assertEqual(len(by_root['main']['contributors']),2)

    def test_smap_inline_uses_exact_class_bound_independent_root(self):
        smap = 'SMAP\nSource.kt\nKotlin\n*S Kotlin\n*F\n+ 1 Source.kt\np/A\n+ 2 Source.kt\nq/B\n*L\n1#1,2:1\n1#2:3\n*E\n'
        rows = self.rows('p/A\tSource.kt\tinlineCall()I\t3\t1\t0\nq/B\tSource.kt\tinlineBody()I\t1\t0\t1\n')
        result = normalize(self.bundle,rows,self.metadata(smap),{})
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['source_root_id'],'child')
        self.assertEqual(result[0]['state'],'uncovered')
        self.assertEqual(result[0]['contributors'][0]['original_line'],3)

    def test_wrong_source_out_of_range_and_duplicate_contributor_rejected(self):
        for body in ('p/A\tWrong.kt\ta()I\t1\t1\t0\n',
                     'p/A\tSource.kt\ta()I\t99\t1\t0\n',
                     'p/A\tSource.kt\ta()I\t1\t1\t0\np/A\tSource.kt\ta()I\t1\t1\t0\n'):
            with self.assertRaises(ValueError):
                normalize(self.bundle,self.rows(body),self.metadata(),{})

    def test_unsupported_or_ambiguous_smap_rejected(self):
        for text in ('invalid','SMAP\na\nKotlin\n*S Kotlin\n*F\n1 a\n*L\n1#1:1\n2#1:1\n*E'):
            with self.assertRaises(ValueError):
                kotlin_map(text)

    def test_engine_copy_exclusion_cannot_acquire_a_green_line(self):
        rows = self.rows('p/A\tSource.kt\ta()I\t1\t1\t0\nq/B\tSource.kt\tb()I\t1\t0\t1\n')
        result = normalize(self.bundle,rows,self.metadata(),{'p/A':'agp-copy'})
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['state'],'uncovered')


if __name__ == '__main__':
    unittest.main()
