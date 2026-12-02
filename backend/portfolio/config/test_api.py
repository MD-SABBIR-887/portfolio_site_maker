import io
import os
import shutil
import tempfile
import zipfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from .models import Asset, Portfolio, Section

User = get_user_model()

HERO = {'name': 'Jane Doe', 'headline': 'Full-stack developer', 'tagline': 'I build web apps.'}
RAW = {
    'basics': {'name': 'Jane Doe', 'role': 'Developer', 'tone': 'friendly'},
    'skills': [{'name': 'React'}],
    'contact': {'email': 'jane@example.com', 'socials': []},
}

FAKE_CONTENT = {
    'hero': HERO,
    'skills': {'groups': [{'category': 'Frontend', 'items': [{'name': 'React'}]}]},
    'experience': {'items': [{'company': 'Acme', 'role': 'Dev'}]},
    'projects': {'items': [{'title': 'App'}]},
    'contact': {'heading': 'Say hi', 'email': 'jane@example.com'},
}


def fake_generate(section_type, raw_input):
    return dict(FAKE_CONTENT[section_type])


def png_file(name='avatar.png'):
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), 'red').save(buf, 'PNG')
    buf.seek(0)
    buf.name = name
    return buf


class APITestBase(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='jane', email='jane@example.com', password='x')
        self.other = User.objects.create_user(username='bob', email='bob@example.com', password='x')
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.portfolio = Portfolio.objects.create(owner=self.user, title='Jane Doe — Portfolio')

    def url(self, path):
        return f'/api/{path}'


class PortfolioCrudTests(APITestBase):
    def test_requires_auth(self):
        self.assertEqual(APIClient().get(self.url('portfolios/')).status_code, 401)

    def test_create_list_detail(self):
        res = self.client.post(self.url('portfolios/'), {'title': 'Second site'}, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['slug'], 'second-site')
        self.assertEqual(res.data['sections'], [])
        self.assertEqual(res.data['theme']['preset'], 'minimal')

        Portfolio.objects.create(owner=self.other, title='Not mine')
        res = self.client.get(self.url('portfolios/'))
        self.assertEqual({p['title'] for p in res.data}, {'Jane Doe — Portfolio', 'Second site'})

    def test_other_users_portfolio_is_404(self):
        theirs = Portfolio.objects.create(owner=self.other, title='Not mine')
        for method in ('get', 'patch', 'delete'):
            res = getattr(self.client, method)(self.url(f'portfolios/{theirs.id}/'), {}, format='json')
            self.assertEqual(res.status_code, 404, method)

    def test_patch_raw_input_merges_top_level_keys(self):
        p = self.url(f'portfolios/{self.portfolio.id}/')
        self.client.patch(p, {'raw_input': {'basics': {'name': 'Jane'}}}, format='json')
        res = self.client.patch(p, {'raw_input': {'skills': [{'name': 'Go'}]}}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['raw_input'], {'basics': {'name': 'Jane'}, 'skills': [{'name': 'Go'}]})

        res = self.client.patch(p, {'raw_input': {'basics': {'tone': 'grumpy'}}}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_patch_theme(self):
        p = self.url(f'portfolios/{self.portfolio.id}/')
        res = self.client.patch(p, {'theme': {'colors': {'primary': '#22d3ee'}}}, format='json')
        self.assertEqual(res.data['theme']['colors']['primary'], '#22d3ee')
        self.assertEqual(res.data['theme']['colors']['background'], '#ffffff')

        res = self.client.patch(p, {'theme': {'preset': 'dark-pro'}}, format='json')
        self.assertEqual(res.data['theme']['colors']['background'], '#0b1120')
        self.assertEqual(res.data['theme']['mode'], 'dark')

        for bad in ({'preset': 'nope'}, {'colors': {'primary': 'red'}},
                    {'font_body': 'x;}body{display:none'}):
            self.assertEqual(self.client.patch(p, {'theme': bad}, format='json').status_code, 400, bad)

    def test_put_not_allowed_and_delete(self):
        p = self.url(f'portfolios/{self.portfolio.id}/')
        self.assertEqual(self.client.put(p, {'title': 'x'}, format='json').status_code, 405)
        self.assertEqual(self.client.delete(p).status_code, 204)
        self.assertFalse(Portfolio.objects.filter(pk=self.portfolio.id).exists())


class SectionTests(APITestBase):
    def add(self, type_, content, **extra):
        return self.client.post(
            self.url(f'portfolios/{self.portfolio.id}/sections/'),
            {'type': type_, 'content': content, **extra}, format='json',
        )

    def test_add_list_and_validation(self):
        res = self.add('hero', HERO)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['order'], 0)
        self.assertEqual(self.add('custom', {'heading': 'A', 'body': 'B'}).data['order'], 1)

        res = self.add('hero', {'name': 'No headline'})
        self.assertEqual(res.status_code, 400)
        self.assertIn('headline', str(res.data['content']))
        self.assertEqual(self.add('banner', {}).status_code, 400)

        res = self.client.get(self.url(f'portfolios/{self.portfolio.id}/sections/'))
        self.assertEqual([s['type'] for s in res.data], ['hero', 'custom'])

    def test_patch_content_creates_revision_visible_does_not(self):
        sid = self.add('custom', {'heading': 'A', 'body': 'B'}).data['id']
        url = self.url(f'sections/{sid}/')

        res = self.client.patch(url, {'content': {'heading': 'A2', 'body': 'B'}}, format='json')
        self.assertEqual(res.status_code, 200)
        self.client.patch(url, {'visible': False}, format='json')
        revs = self.client.get(self.url(f'sections/{sid}/revisions/')).data
        self.assertEqual([r['source'] for r in revs], ['manual', 'manual'])  # create + content edit
        self.assertEqual(revs[0]['content']['heading'], 'A2')

        res = self.client.patch(url, {'content': {'heading': 'only'}}, format='json')
        self.assertEqual(res.status_code, 400)

    def test_revert(self):
        sid = self.add('custom', {'heading': 'v1', 'body': ''}).data['id']
        first_rev = Section.objects.get(pk=sid).revisions.get().id
        self.client.patch(self.url(f'sections/{sid}/'), {'content': {'heading': 'v2', 'body': ''}}, format='json')

        res = self.client.post(self.url(f'sections/{sid}/revert/{first_rev}/'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['content']['heading'], 'v1')
        self.assertIn('revision_id', res.data)
        self.assertEqual(Section.objects.get(pk=sid).revisions.first().source, 'revert')
        self.assertEqual(self.client.post(self.url(f'sections/{sid}/revert/999999/')).status_code, 404)

    def test_reorder(self):
        a = self.add('hero', HERO).data['id']
        b = self.add('custom', {'heading': 'B', 'body': ''}).data['id']
        url = self.url(f'portfolios/{self.portfolio.id}/sections/reorder/')

        res = self.client.post(url, {'order': [b, a]}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['sections'], [{'id': b, 'order': 0}, {'id': a, 'order': 1}])
        self.assertEqual(self.client.post(url, {'order': [b]}, format='json').status_code, 400)
        self.assertEqual(self.client.post(url, {'order': [a, a]}, format='json').status_code, 400)

    def test_other_users_section_is_404_and_delete(self):
        sid = self.add('custom', {'heading': 'A', 'body': ''}).data['id']
        intruder = APIClient()
        intruder.force_authenticate(self.other)
        self.assertEqual(intruder.get(self.url(f'sections/{sid}/')).status_code, 404)
        self.assertEqual(self.client.delete(self.url(f'sections/{sid}/')).status_code, 204)


@patch('ai.generators.generate_section', side_effect=fake_generate)
class GenerationTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.portfolio.raw_input = RAW
        self.portfolio.save()

    def test_generate_all_then_again_in_place(self, _mock):
        url = self.url(f'portfolios/{self.portfolio.id}/generate/')
        res = self.client.post(url, {}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual([s['type'] for s in res.data['sections']],
                         ['hero', 'skills', 'experience', 'projects', 'contact'])
        self.assertEqual([s['order'] for s in res.data['sections']], [0, 1, 2, 3, 4])

        hero_id = res.data['sections'][0]['id']
        res = self.client.post(url, {'types': ['hero']}, format='json')
        self.assertEqual(res.data['sections'][0]['id'], hero_id)
        self.assertEqual(Section.objects.filter(portfolio=self.portfolio).count(), 5)
        self.assertEqual(Section.objects.get(pk=hero_id).revisions.count(), 2)

    def test_generate_validation(self, _mock):
        url = self.url(f'portfolios/{self.portfolio.id}/generate/')
        self.assertEqual(self.client.post(url, {'types': ['custom']}, format='json').status_code, 400)
        self.portfolio.raw_input = {}
        self.portfolio.save()
        self.assertEqual(self.client.post(url, {}, format='json').status_code, 400)

    def test_regenerate_and_edit_prompt(self, _mock):
        section = Section.objects.create(portfolio=self.portfolio, type='hero', content=HERO)
        res = self.client.post(self.url(f'sections/{section.id}/regenerate/'))
        self.assertEqual(res.status_code, 200)
        self.assertIn('revision_id', res.data)

        edited = {**HERO, 'bio': 'Casual bio.'}
        with patch('ai.generators.edit_section', return_value=edited) as edit:
            res = self.client.post(self.url(f'sections/{section.id}/edit-prompt/'),
                                   {'prompt': 'make the bio more casual'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['content']['bio'], 'Casual bio.')
        edit.assert_called_once_with('hero', HERO, RAW, 'make the bio more casual')
        rev = section.revisions.first()
        self.assertEqual((rev.source, rev.prompt), ('prompt_edit', 'make the bio more casual'))

        custom = Section.objects.create(portfolio=self.portfolio, type='custom', content={'heading': 'a', 'body': 'b'})
        self.assertEqual(self.client.post(self.url(f'sections/{custom.id}/regenerate/')).status_code, 400)


FULL_RAW = {
    'basics': {'name': 'Jane Doe', 'role': 'Developer', 'location': 'Dhaka', 'notes': 'I build web apps.',
               'avatar_asset_id': 7},
    'skills': [{'name': 'React', 'category': 'Frontend', 'level': 'Advanced'},
               {'name': 'Django', 'level': 'guru'}, {'name': 'Vue', 'category': 'Frontend'}],
    'experience': [{'company': 'Acme', 'role': 'Dev', 'start': 'Mar 2022', 'notes': '- Built X\n\n* Shipped Y'}],
    'projects': [{'name': 'App', 'tech': ['React'], 'link': 'https://app.example.com', 'image_asset_id': 3}],
    'contact': {'email': 'jane@example.com', 'socials': [{'platform': 'github', 'url': 'https://github.com/jane'}]},
}


@override_settings(GEMINI_API_KEY='')
class BuildWithoutAITests(APITestBase):
    """build/ works with no API key and copies the details verbatim."""

    def build(self, raw, body=None):
        self.portfolio.raw_input = raw
        self.portfolio.save()
        return self.client.post(self.url(f'portfolios/{self.portfolio.id}/build/'), body or {}, format='json')

    def test_builds_every_section_from_details(self):
        res = self.build(FULL_RAW)
        self.assertEqual(res.status_code, 200)
        by_type = {s['type']: s['content'] for s in res.data['sections']}
        self.assertEqual(list(by_type), ['hero', 'skills', 'experience', 'projects', 'contact'])
        self.assertEqual(res.data['skipped'], [])

        hero = by_type['hero']
        self.assertEqual((hero['name'], hero['headline'], hero['avatar_asset_id']), ('Jane Doe', 'Developer', 7))
        self.assertEqual((hero['tagline'], hero['bio']), ('Based in Dhaka', 'I build web apps.'))
        self.assertEqual(hero['cta_primary']['href'], '#projects')
        self.assertEqual(hero['cta_secondary']['href'], '#contact')
        self.assertEqual(by_type['skills']['groups'], [
            {'category': 'Frontend', 'items': [{'name': 'React', 'level': 'advanced'}, {'name': 'Vue'}]},
            {'category': 'Skills', 'items': [{'name': 'Django'}]},
        ])
        self.assertEqual(by_type['experience']['items'][0]['highlights'], ['Built X', 'Shipped Y'])
        project = by_type['projects']['items'][0]
        self.assertEqual((project['links'], project['image_asset_id']), ({'live': 'https://app.example.com'}, 3))
        self.assertEqual(by_type['contact']['email'], 'jane@example.com')

        section = Section.objects.get(portfolio=self.portfolio, type='hero')
        self.assertEqual(section.revisions.first().source, 'build')

    def test_skips_empty_parts_and_updates_in_place(self):
        res = self.build({'basics': {'name': 'Jane'}, 'skills': []})
        self.assertEqual([s['type'] for s in res.data['sections']], ['hero'])
        self.assertEqual(res.data['skipped'], ['skills', 'experience', 'projects', 'contact'])
        self.assertNotIn('cta_primary', res.data['sections'][0]['content'])

        hero_id = res.data['sections'][0]['id']
        res = self.build({'basics': {'name': 'Jane', 'role': 'Designer'}}, {'types': ['hero']})
        self.assertEqual(res.data['sections'][0]['id'], hero_id)
        self.assertEqual(res.data['sections'][0]['content']['headline'], 'Designer')

    def test_nothing_to_build(self):
        self.assertEqual(self.build({}).status_code, 400)
        self.assertEqual(self.build({'basics': {'tone': 'bold'}}).status_code, 400)


@override_settings(GEMINI_API_KEY='')
class AINotConfiguredTests(APITestBase):
    def test_generate_returns_503_without_key(self):
        self.portfolio.raw_input = RAW
        self.portfolio.save()
        res = self.client.post(self.url(f'portfolios/{self.portfolio.id}/generate/'), {}, format='json')
        self.assertEqual(res.status_code, 503)
        self.assertIn('GEMINI_API_KEY', res.data['detail'])


class AssetPreviewExportTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def upload(self):
        return self.client.post(
            self.url(f'portfolios/{self.portfolio.id}/assets/'),
            {'file': png_file(), 'kind': 'avatar', 'alt_text': 'Jane smiling'}, format='multipart',
        )

    def test_upload_list_delete(self):
        res = self.upload()
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data['url'].startswith('/media/assets/'))
        asset = Asset.objects.get(pk=res.data['id'])
        path = asset.file.path

        self.assertEqual(len(self.client.get(self.url(f'portfolios/{self.portfolio.id}/assets/')).data), 1)
        res = self.client.delete(self.url(f'portfolios/{self.portfolio.id}/assets/{asset.id}/'))
        self.assertEqual(res.status_code, 204)
        self.assertFalse(Asset.objects.exists())
        self.assertFalse(os.path.exists(path))

        bad = io.BytesIO(b'not an image')
        bad.name = 'x.png'
        res = self.client.post(self.url(f'portfolios/{self.portfolio.id}/assets/'), {'file': bad}, format='multipart')
        self.assertEqual(res.status_code, 400)

    def test_preview_escapes_and_strips_unsafe_links(self):
        asset_id = self.upload().data['id']
        Section.objects.create(portfolio=self.portfolio, type='hero', order=0, content={
            **HERO, 'name': '<script>alert(1)</script>', 'avatar_asset_id': asset_id,
            'cta_primary': {'label': 'Bad', 'href': 'javascript:alert(1)'},
        })
        Section.objects.create(portfolio=self.portfolio, type='custom', order=1, visible=False,
                               content={'heading': 'Hidden', 'body': 'x'})

        res = self.client.get(self.url(f'portfolios/{self.portfolio.id}/preview/'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'text/html; charset=utf-8')
        html = res.content.decode()
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)
        self.assertNotIn('javascript:', html)
        self.assertNotIn('Hidden', html)
        self.assertIn('http://testserver/media/assets/', html)
        self.assertIn('--color-primary', html)  # CSS inlined

    def test_export_zip(self):
        asset_id = self.upload().data['id']
        Section.objects.create(portfolio=self.portfolio, type='hero', content={**HERO, 'avatar_asset_id': asset_id})

        res = self.client.get(self.url(f'portfolios/{self.portfolio.id}/export/'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'application/zip')
        self.assertIn('attachment; filename="jane-doe-portfolio.zip"', res['Content-Disposition'])

        zf = zipfile.ZipFile(io.BytesIO(b''.join(res.streaming_content)))
        names = zf.namelist()
        self.assertIn('index.html', names)
        self.assertIn('styles.css', names)
        self.assertIn('README.txt', names)
        image = next(n for n in names if n.startswith('assets/'))
        html = zf.read('index.html').decode()
        self.assertIn(f'src="{image}"', html)
        self.assertIn('href="styles.css"', html)
        self.assertIn(':root', zf.read('styles.css').decode())
