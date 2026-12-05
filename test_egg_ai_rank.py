import unittest
from datetime import datetime,timezone
from egg_ai_rank import rank,old_score,percent
NOW=datetime(2026,12,5,tzinfo=timezone.utc)
def p(title,score,src='reddit',url='',**kw):
    return dict(title=title,score=score,_source=src,url=url,comments=20,body='',created='2026-12-04',**kw)
POSTS=[p('CUDA kernel inference engine',12000,'github','https://github.com/example/kernel',stars_gained=12000),p('How AI privacy affects everyday work and email',220,url='https://openai.com/example',discussion_url='https://reddit.com/r/example/comments/a'),p('How AI privacy affects everyday work and email: guide',160,'hn','https://openai.com/example?utm_source=hn',discussion_url='https://news.ycombinator.com/item?id=1'),p('Why AI search mistakes matter for students',180,url='https://reddit.com/r/example/comments/b'),p('New model rumor',900,url='https://reddit.com/r/example/comments/c'),p('Tensor compiler benchmark',4000,'github','https://github.com/example/compiler',stars_gained=4000)]
class Tests(unittest.TestCase):
    def test_order(self):self.assertEqual(sorted(POSTS,key=old_score,reverse=True)[0]['_source'],'github');self.assertIn('privacy',rank(POSTS,NOW)[0]['title'])
    def test_dedup(self):self.assertEqual(len(rank(POSTS,NOW)),5);self.assertEqual(len(rank(POSTS,NOW)[0]['related_sources']),2)
    def test_heat(self):self.assertEqual(percent([1],1),50);self.assertEqual(percent([1,2,3],2),percent([100,200,300],200))
    def test_github_date(self):self.assertFalse(next(x for x in rank(POSTS,NOW) if x['_source']=='github')['freshness_known'])
    def test_links(self):self.assertEqual(len([s for s in rank(POSTS,NOW)[0]['related_sources'] if s['discussion_url']]),2)
    def test_stale(self):
        a=p('AI guide',100,created_unused=True);b=dict(a,created='2026-11-01');self.assertGreater(rank([a],NOW)[0]['components']['freshness'],rank([b],NOW)[0]['components']['freshness'])
if __name__=='__main__':unittest.main()
