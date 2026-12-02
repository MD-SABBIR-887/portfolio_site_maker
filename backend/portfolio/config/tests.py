from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Portfolio, Section, SectionRevision, default_theme

User = get_user_model()


class PortfolioModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='jane', email='jane@example.com', password='x', gender='female'
        )

    def test_slug_is_generated_and_unique(self):
        a = Portfolio.objects.create(owner=self.user, title='Jane Doe — Portfolio')
        b = Portfolio.objects.create(owner=self.user, title='Jane Doe — Portfolio')
        self.assertEqual(a.slug, 'jane-doe-portfolio')
        self.assertEqual(b.slug, 'jane-doe-portfolio-2')

    def test_defaults(self):
        p = Portfolio.objects.create(owner=self.user, title='Mine')
        self.assertEqual(p.raw_input, {})
        self.assertEqual(p.theme, default_theme())
        self.assertEqual(list(self.user.portfolios.all()), [p])

    def test_deleting_portfolio_cascades(self):
        p = Portfolio.objects.create(owner=self.user, title='Mine')
        s = Section.objects.create(portfolio=p, type='custom', content={'heading': 'H', 'body': 'B'})
        s.snapshot(SectionRevision.Source.MANUAL)
        p.delete()
        self.assertEqual(Section.objects.count(), 0)
        self.assertEqual(SectionRevision.objects.count(), 0)


class SectionModelTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username='jane', email='jane@example.com', password='x')
        self.portfolio = Portfolio.objects.create(owner=user, title='Mine')

    def section(self, type_, content):
        return Section(portfolio=self.portfolio, type=type_, content=content)

    def test_valid_content_passes(self):
        self.section('hero', {'name': 'Jane', 'headline': 'Developer', 'avatar_asset_id': None}).full_clean()
        self.section('skills', {'groups': [{'category': 'Frontend', 'items': [{'name': 'React', 'level': 'advanced'}]}]}).full_clean()
        self.section('projects', {'items': [{'title': 'App', 'tech': ['Django'], 'featured': True}]}).full_clean()

    def test_invalid_content_fails_with_path(self):
        with self.assertRaises(ValidationError) as ctx:
            self.section('hero', {'name': 'Jane'}).full_clean()
        self.assertIn("'headline' is a required property", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx:
            self.section('skills', {'groups': [{'category': 'X', 'items': [{'name': 'Go', 'level': 'god'}]}]}).full_clean()
        self.assertIn('groups.0.items.0.level', str(ctx.exception))

    def test_ordering_and_snapshot(self):
        s2 = Section.objects.create(portfolio=self.portfolio, type='custom', order=1, content={'heading': 'B', 'body': ''})
        s1 = Section.objects.create(portfolio=self.portfolio, type='custom', order=0, content={'heading': 'A', 'body': ''})
        self.assertEqual(list(self.portfolio.sections.all()), [s1, s2])

        rev = s1.snapshot(SectionRevision.Source.PROMPT_EDIT, prompt='make it casual')
        self.assertEqual(rev.content, {'heading': 'A', 'body': ''})
        self.assertEqual(rev.prompt, 'make it casual')
