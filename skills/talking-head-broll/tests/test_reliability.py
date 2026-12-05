import copy
import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from test_workflow import sample
from eligibility import identity, inspected, license_ok, recommendation, credits
from project import fingerprint, validate_project, selection_manifest, asset_url
from media import materialize, verified_file, import_media
from transcript import parse_text
from sources import search_project
from source_refresh import merge_candidate, refresh_project
from review import build


def ready_sample():
    p=sample();c=p['beats'][0]['candidates'][0]
    c['license'].update(url='https://mixkit.co/license/#videoFree',checked_at=datetime.now(timezone.utc).isoformat(),attribution_required=False)
    c['verification'].update(asset=identity(c),range={'in':1,'out':4},file_sha256=hashlib.sha256(b'video').hexdigest())
    return p


class ReliabilityTests(unittest.TestCase):
    def test_routine_license_recheck_preserves_revision(self):
        p=ready_sample();before=fingerprint(p)
        p['beats'][0]['candidates'][0]['license']['checked_at']=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
        self.assertEqual(before,fingerprint(p))
    def test_trim_change_needs_new_inspection(self):
        p=ready_sample();c=p['beats'][0]['candidates'][0]
        self.assertTrue(inspected(c))
        self.assertFalse(inspected(c,{'in':5,'out':8}))
        s={'project_id':p['id'],'fingerprint':fingerprint(p),'choices':{},'trims':{'B01':{c['id']:{'in':5,'out':8}}}}
        self.assertFalse(selection_manifest(p,s)['decisions'][0]['recommendation_ready'])
    def test_review_cannot_be_reused_for_changed_file(self):
        c=ready_sample()['beats'][0]['candidates'][0];c['download_url']='https://assets.mixkit.co/videos/2/2.mp4'
        self.assertFalse(inspected(c))
    def test_id_collision_across_beats_rejected(self):
        p=ready_sample();b=copy.deepcopy(p['beats'][0]);b.update(id='B02',start=4,end=5)
        p['beats'][0]['end']=4;b['candidates'][0]['trim']=None
        b['candidates'][0]['source_url']='https://mixkit.co/free-stock-video/other-2/';p['beats'].append(b)
        with self.assertRaisesRegex(ValueError,'conflicting'):validate_project(p)
    def test_asset_and_license_changes_invalidate_selection_revision(self):
        p=ready_sample();old=fingerprint(p);p['beats'][0]['candidates'][0]['source_url']='https://mixkit.co/free-stock-video/other-2/'
        self.assertNotEqual(old,fingerprint(p))
        old=fingerprint(p);p['beats'][0]['candidates'][0]['license']['status']='unknown';self.assertNotEqual(old,fingerprint(p))
    def test_mixed_bad_subtitles_fail_loudly(self):
        text='1\n00:00:00,000 --> 00:00:01,000\nOne\n\n2\n00:00:02,00 --> 00:00:03,000\nTwo\n\n3\n00:00:04,000 --> 00:00:05,000\nThree'
        with self.assertRaisesRegex(ValueError,'block 2'):parse_text(text,'x.srt')
    def test_missing_license_evidence_never_recommends(self):
        p=sample();self.assertFalse(selection_manifest(p)['decisions'][0]['recommendation_ready'])
    def test_old_license_and_missing_credit_fail(self):
        c=ready_sample()['beats'][0]['candidates'][0]
        c['license']['checked_at']=(datetime.now(timezone.utc)-timedelta(days=31)).isoformat();self.assertFalse(license_ok(c))
        c=ready_sample()['beats'][0]['candidates'][0];c['license']['attribution_required']=True;self.assertFalse(license_ok(c))
    def test_restricted_use_must_match_evidenced_purpose(self):
        c=ready_sample()['beats'][0]['candidates'][0];c['license'].update(status='restricted',allowed_uses=['editorial'],conditions_confirmed=True,conditions='News only')
        self.assertTrue(license_ok(c,'editorial'));self.assertFalse(license_ok(c,'commercial'));self.assertFalse(license_ok(c,'educational'))
    def test_refresh_updates_facts_without_erasing_editorial_work(self):
        old=ready_sample()['beats'][0]['candidates'][0];fresh=copy.deepcopy(old);fresh['license']['status']='restricted'
        fresh['reason']='New metadata';merged=merge_candidate(old,fresh)
        self.assertEqual(merged['license']['status'],'restricted');self.assertEqual(merged['reason'],old['reason']);self.assertEqual(merged['trim'],old['trim'])
    def test_refresh_failure_invalidates_license_gate(self):
        p=ready_sample()
        with tempfile.TemporaryDirectory() as d,patch('sources.mixkit_detail',side_effect=ValueError('Blocked')):
            result=refresh_project(p,d)
        self.assertFalse(license_ok(result['beats'][0]['candidates'][0]));self.assertTrue(license_ok(p['beats'][0]['candidates'][0]))
    def test_cache_source_and_checksum_must_match(self):
        c=ready_sample()['beats'][0]['candidates'][0];info={'duration':8,'width':1280,'height':720}
        with tempfile.TemporaryDirectory() as d,patch('media.fetch',return_value=(b'video','video/mp4')) as fetch,patch('media.probe',return_value=info):
            path,_=materialize(c,d);self.assertIsNotNone(verified_file(c,d));materialize(c,d);self.assertEqual(fetch.call_count,1)
            path.write_bytes(b'changed');self.assertIsNone(verified_file(c,d));materialize(c,d);self.assertEqual(fetch.call_count,2)
            c['download_url']='https://assets.mixkit.co/videos/2/2.mp4';materialize(c,d);self.assertEqual(fetch.call_count,3)
    def test_download_url_alone_is_not_delivery(self):
        p=ready_sample();r=selection_manifest(p)['decisions'][0]
        self.assertTrue(r['recommendation_ready']);self.assertFalse(r['ready_to_edit'])
    def test_verified_file_completes_delivery(self):
        p=ready_sample();c=p['beats'][0]['candidates'][0];info={'duration':8,'width':1280,'height':720}
        with tempfile.TemporaryDirectory() as d,patch('media.fetch',return_value=(b'video','video/mp4')),patch('media.probe',return_value=info):
            materialize(c,d);self.assertTrue(selection_manifest(p,media_dir=d)['decisions'][0]['ready_to_edit'])
    def test_credits_track_actual_choices(self):
        p=ready_sample();c=p['beats'][0]['candidates'][0];c['license'].update(attribution_required=True,attribution='Author / CC BY')
        self.assertIn('Author / CC BY',credits(selection_manifest(p)))
        p['beats'][0]['selected']=None;self.assertNotIn('Author / CC BY',credits(selection_manifest(p)))
    def test_new_verified_source_can_enter_project(self):
        asset_url('https://www.genome.gov/27555967/laboratory-broll-from-nhgri')
        asset_url('https://www.rawpixel.com/video/17279430/video-public-domain-nature-landscape')
        with self.assertRaises(ValueError):asset_url('https://www.rawpixel.com/')
    def test_large_search_batches_preserve_input(self):
        p=ready_sample();p['transcript']['timing']='untimed'
        for c in p['transcript']['cues']:c['start']=c['end']=None
        base=p['beats'][0];base['start']=base['end']=None
        p['beats']=[dict(copy.deepcopy(base),id='B'+str(i),queries=['query '+str(i)]) for i in range(45)]
        original=copy.deepcopy(p)
        with patch('sources.search_mixkit',return_value=([],[])) as search: result=search_project(p,'unused')
        self.assertEqual(search.call_count,45);self.assertEqual(p,original);self.assertEqual(len(result['search_report']),45)
    def test_inspected_hash_must_match_delivered_file(self):
        p=ready_sample();c=p['beats'][0]['candidates'][0]
        with tempfile.TemporaryDirectory() as d,patch('media.fetch',return_value=(b'video','video/mp4')),patch('media.probe',return_value={'duration':8,'width':1280,'height':720}):
            materialize(c,d);c['verification']['file_sha256']='0'*64
            self.assertFalse(selection_manifest(p,media_dir=d)['decisions'][0]['ready_to_edit'])
    def test_builder_ignores_unverified_local_paths(self):
        import re
        p=ready_sample();c=p['beats'][0]['candidates'][0];c['local_preview']='media/mixkit-1.mp4'
        with tempfile.TemporaryDirectory() as d:
            output=build(p,d);payload=re.search(r'<script id="project-data" type="application/json">(.*?)</script>',output.read_text(),re.S)[1]
            item=json.loads(payload)['beats'][0]['candidates'][0]
            self.assertNotIn('local_preview',item);self.assertIsNone(item['delivery'])
    def test_multiple_clips_on_one_source_page_keep_their_credits(self):
        c=ready_sample()['beats'][0]['candidates'][0];c['license']['attribution']='First author'
        d=copy.deepcopy(c);d['id']='second';d['license']['attribution']='Second author'
        text=credits({'decisions':[{'candidate':c},{'candidate':d}]})
        self.assertIn('First author',text);self.assertIn('Second author',text)
    def test_dareful_primary_item_excludes_sponsored_video(self):
        from dareful import dareful_detail
        markup='<div itemtype="http://schema.org/VideoObject"><h1 itemprop="name" content="Real clip"></h1><a href="https://creativecommons.org/licenses/by/4.0/">License</a><meta itemprop="contentURL" content="https://stream.mux.com/real.m3u8"><meta itemprop="duration" content="PT4S"></div><div itemtype="http://schema.org/VideoObject"><meta itemprop="contentURL" content="https://paid.example/ad.mp4"></div>'
        with patch('dareful.page',return_value=markup):c=dareful_detail('https://dareful.com/test-clip/','unused')
        self.assertEqual(c['preview_url'],'https://stream.mux.com/real.m3u8');self.assertIsNone(c['download_url']);self.assertTrue(c['license']['attribution_required'])
    def test_browser_and_python_gates_agree(self):
        # Same evidence cases exercise both implementations, without duplicating their internals.
        c=ready_sample()['beats'][0]['candidates'][0];cases=[]
        for name in ('valid','changed_trim','missing_license','changed_source','restricted'):
            x=copy.deepcopy(c);purpose='commercial'
            if name=='changed_trim':x['trim']={'in':5,'out':8}
            if name=='missing_license':x['license']={'status':'free-commercial'}
            if name=='changed_source':x['download_url']='https://assets.mixkit.co/other.mp4'
            if name=='restricted':x['license'].update(status='restricted',conditions='News only',conditions_confirmed=True,allowed_uses=['editorial']);purpose='editorial'
            cases.append({'candidate':x,'purpose':purpose})
        js=pathlib.Path(__file__).resolve().parents[1]/'assets/eligibility.js'
        script=js.read_text()+"\nconst cases="+json.dumps(cases)+";console.log(JSON.stringify(cases.map(x=>recommendationReady(x.candidate,x.candidate.trim,'source',x.purpose))));"
        result=subprocess.run(['node','-e',script],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout),[recommendation(x['candidate'],'source',x['purpose']) for x in cases])


if __name__=='__main__':unittest.main()
