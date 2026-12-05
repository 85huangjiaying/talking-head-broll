import copy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
from transcript import parse_text
from project import validate_project, selection_manifest, fingerprint, export_csv, asset_url
from review import build
from sources import mixkit_detail, search_project, checked_url, RedirectGuard, freenature_detail, search_freenature


def sample():
    t = parse_text('1\n00:00:00,000 --> 00:00:05,000\n订单开始了。', 'a.srt')
    c = {'id':'mixkit-1','title':'Box','source_url':'https://mixkit.co/free-stock-video/boxes-1/',
         'duration':8,'download_url':'https://assets.mixkit.co/videos/1/1-720.mp4',
         'reason':'Shows the box','license':{'status':'free-commercial'},
         'verification':{'level':'frames','note':'Inspected 1, 2, 3s'},'trim':{'in':1,'out':4}}
    return {'version':1,'id':'test','title':'Test','aspect':'16:9','transcript':t,
        'beats':[{'id':'B01','cue_ids':['C0001'],'start':0,'end':5,'suggested_duration':3,'route':'stock',
                  'intent':'Order','visual':'Box','reason':'Illustration','queries':['box'],
                  'candidates':[c],'selected':'mixkit-1'}]}


class WorkflowTests(unittest.TestCase):
    def test_plain_text_has_no_fake_timecodes(self):
        t=parse_text('经济增长了。你看到了什么？\n先核对出处。')
        self.assertEqual(t['timing'],'untimed');self.assertEqual(len(t['cues']),3)
        self.assertTrue(all(c['start'] is None and c['end'] is None for c in t['cues']))
    def test_srt_bom_crlf_and_multiline(self):
        t=parse_text('\ufeff1\r\n00:00:01,200 --> 00:00:03,700\r\n第一行\r\n第二行\r\n\r\n2\r\n00:00:04,000 --> 00:00:05,000\r\n结尾','x.srt')
        self.assertEqual(t['cues'][0]['text'],'第一行\n第二行');self.assertEqual(t['cues'][1]['start'],4)
    def test_vtt_settings(self):
        t=parse_text('WEBVTT\n\nhello\n00:01.100 --> 00:02.200 align:start\n<b>Hello</b>','x.vtt')
        self.assertEqual(t['cues'][0]['start'],1.1);self.assertEqual(t['cues'][0]['text'],'Hello')
    def test_reject_malformed_timing(self):
        for s in ['1\n00:90:00,000 --> 01:00:00,000\nbad','not a subtitle']:
            with self.assertRaises(ValueError):parse_text(s,'x.srt')
    def test_json_words_keep_exact_clock(self):
        t=parse_text(json.dumps({'words':[{'word':'Hello','start':.2,'end':.5}]}),'x.json')
        self.assertEqual(t['cues'][0]['start'],.2)
    def test_wrong_revision_selection_fails(self):
        p=sample()
        with self.assertRaises(ValueError):selection_manifest(p,{'project_id':'wrong','fingerprint':fingerprint(p),'choices':{}})
    def test_explicit_host_is_preserved(self):
        p=sample();m=selection_manifest(p,{'project_id':p['id'],'fingerprint':fingerprint(p),'choices':{'B01':None}})
        self.assertEqual(m['decisions'][0]['route'],'host');self.assertIsNone(m['decisions'][0]['candidate'])
    def test_trim_edits_are_validated_without_mutating_project(self):
        p=sample();s={'project_id':'test','fingerprint':fingerprint(p),'choices':{},'trims':{'B01':{'mixkit-1':{'in':2,'out':5}}}}
        m=selection_manifest(p,s);self.assertEqual(m['decisions'][0]['candidate']['trim']['in'],2)
        self.assertEqual(p['beats'][0]['candidates'][0]['trim']['in'],1)
        s['trims']['B01']['mixkit-1']['out']=10
        with self.assertRaises(ValueError):selection_manifest(p,s)
    def test_exact_claim_cannot_auto_select_generic_footage(self):
        p=sample();p['beats'][0]['route']='evidence'
        with self.assertRaises(ValueError):validate_project(p)
    def test_untimed_is_never_edit_ready(self):
        p=sample();p['transcript']['timing']='untimed'
        for c in p['transcript']['cues']:c['start']=c['end']=None
        p['beats'][0]['start']=p['beats'][0]['end']=None
        self.assertFalse(selection_manifest(p)['decisions'][0]['ready_to_edit'])
    def test_outside_speech_and_nan_rejected(self):
        for field,value in [('end',8),('start',float('nan'))]:
            p=sample();p['beats'][0][field]=value
            with self.assertRaises(ValueError):validate_project(p)
    def test_search_url_is_not_a_candidate(self):
        for u in ['https://mixkit.co/free-stock-video/warehouse/','https://www.pexels.com/search/videos/box/','javascript:alert(1)']:
            with self.assertRaises(ValueError):asset_url(u)
    def test_fetch_cannot_target_local_network(self):
        for u in ['https://127.0.0.1/','https://localhost/','https://assets.mixkit.co.evil.test/','https://mixkit.co@evil.test/','http://mixkit.co/']:
            with self.assertRaises(ValueError):checked_url(u)
    def test_item_license_overrides_category_claim(self):
        video={'@type':'VideoObject','name':'Test','duration':'PT11S','license':'https://mixkit.co/license/#videoRestricted','contentUrl':'https://assets.mixkit.co/videos/1/1.mp4'}
        page='<p>Free commercial stock!</p><script type="application/ld+json">'+json.dumps({'@graph':[video]})+'</script>'
        with patch('sources.page',return_value=page):c=mixkit_detail('https://mixkit.co/free-stock-video/test-1/','unused')
        self.assertEqual(c['license']['status'],'restricted');self.assertIsNone(c['download_url'])
    def test_rerun_search_preserves_editor_decisions(self):
        p=sample();old=copy.deepcopy(p['beats'][0]['candidates'][0]);new=copy.deepcopy(old);new['reason']='New metadata';new['trim']=None
        with patch('sources.search_mixkit',return_value=([new],[])):result=search_project(p,'unused')
        self.assertEqual(result['beats'][0]['candidates'][0]['reason'],old['reason'])
        self.assertEqual(result['beats'][0]['candidates'][0]['trim'],old['trim'])
        self.assertEqual(result['beats'][0]['candidates'][0]['verification'],old['verification'])
    def test_failed_provider_does_not_erase_existing_candidates(self):
        p=sample()
        with patch('sources.search_mixkit',side_effect=ValueError('Source blocked')):result=search_project(p,'unused')
        self.assertEqual(len(result['beats'][0]['candidates']),1);self.assertIn('Source blocked',result['search_report'][0]['warnings'])
    def test_html_data_cannot_break_out_of_script(self):
        p=sample();p['title']='</script><img src=x onerror=alert(1)>'
        with tempfile.TemporaryDirectory() as d:
            path=build(p,d);s=path.read_text()
            self.assertNotIn('</script><img src=x',s);self.assertIn('\\u003c/script>',s)
            self.assertTrue((pathlib.Path(d)/'sources.md').exists())
    def test_csv_formula_is_escaped(self):
        p=sample();p['beats'][0]['candidates'][0]['title']='=WEBSERVICE("evil")'
        self.assertIn("'=WEBSERVICE",export_csv(selection_manifest(p)))

    def test_nature_item_requires_free_video_not_photo_or_paid(self):
        v={'@type':'VideoObject','name':'Clouds','duration':'PT17S','isAccessibleForFree':True,
           'license':'https://freenaturestock.com/license/',
           'contentUrl':'https://cdn.freenaturestock.com/videos/clouds.mp4'}
        def detail(data):
            with patch('sources.page',return_value='<script type="application/ld+json">'+json.dumps(data)+'</script>'):
                return freenature_detail('https://freenaturestock.com/video/clouds/','unused')
        self.assertEqual(detail(v)['license']['status'],'free-commercial')
        v['isAccessibleForFree']=False
        self.assertIsNone(detail(v)['download_url'])
        v['@type']='ImageObject'
        with self.assertRaises(ValueError): detail(v)

    def test_nature_catalog_excludes_photos_and_paid_external_links(self):
        html='<a href="/photo/sunset/">Photo</a><a href="https://paid.example/video/sunset/">Ad</a><a href="/video/sunset/">Video</a>'
        candidate=sample()['beats'][0]['candidates'][0]
        with patch('sources.page',return_value=html), patch('sources.freenature_detail',return_value=candidate) as hydrate:
            found,errors=search_freenature('sunset',3,'unused')
        self.assertEqual(len(found),1);self.assertFalse(errors)
        hydrate.assert_called_once_with('https://freenaturestock.com/video/sunset/','unused')

    def test_multi_source_results_preserve_each_provenance(self):
        p=sample();p['beats'][0]['candidates']=[];p['beats'][0]['selected']=None
        a=sample()['beats'][0]['candidates'][0];b=copy.deepcopy(a);b['id']='fns-clouds'
        b['source_url']='https://freenaturestock.com/video/clouds/'
        with patch('sources.search_mixkit',return_value=([a],[])), patch('sources.search_freenature',return_value=([b],[])):
            result=search_project(p,'unused',providers=('mixkit','freenature'))
        self.assertEqual({c['id'] for c in result['beats'][0]['candidates']},{'mixkit-1','fns-clouds'})
        self.assertEqual({r['provider'] for r in result['search_report']},{'mixkit','freenature'})


if __name__=='__main__':unittest.main()
