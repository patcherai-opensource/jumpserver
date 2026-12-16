from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from common.drf.filters import NotOrRelFilterBackend
from users.api.group import UserGroupViewSet
from users.api.mixins import UserQuerysetMixin


class NotOrRelOrgFilterTests(SimpleTestCase):
    def setUp(self):
        self.backend = NotOrRelFilterBackend()

    @staticmethod
    def make_queryset(fields=()):
        where = SimpleNamespace(negated=False, connector='AND')
        model = SimpleNamespace(_meta=SimpleNamespace(fields=[
            SimpleNamespace(name=name) for name in fields
        ]))
        return SimpleNamespace(model=model, query=SimpleNamespace(where=where),
                               _result_cache=None)

    def test_group_requests_cannot_change_org_predicate(self):
        # The same filter backend is used for collection and object lookups.
        for method, action in (('GET', 'list'), ('GET', 'retrieve'),
                               ('PATCH', 'partial_update'), ('DELETE', 'destroy')):
            for rel in ('not', 'or'):
                with self.subTest(method=method, action=action, rel=rel):
                    queryset = self.make_queryset()
                    request = SimpleNamespace(method=method, query_params={'_rel': rel})
                    view = UserGroupViewSet()
                    view.action = action
                    with self.assertRaises(ValidationError):
                        self.backend.filter_queryset(request, queryset, view)
                    self.assertFalse(queryset.query.where.negated)
                    self.assertEqual(queryset.query.where.connector, 'AND')

    def test_org_model_is_protected_without_org_view_mixin(self):
        for rel in ('not', 'or'):
            with self.subTest(rel=rel):
                queryset = self.make_queryset(fields=('id', 'org_id'))
                request = SimpleNamespace(query_params={'_rel': rel})
                with self.assertRaises(ValidationError):
                    self.backend.filter_queryset(request, queryset, SimpleNamespace())
                self.assertFalse(queryset.query.where.negated)
                self.assertEqual(queryset.query.where.connector, 'AND')

    def test_org_foreign_key_is_protected_without_org_view_mixin(self):
        queryset = self.make_queryset()
        queryset.model._meta.fields = [SimpleNamespace(name='org', attname='org_id')]
        request = SimpleNamespace(query_params={'_rel': 'not'})
        with self.assertRaises(ValidationError):
            self.backend.filter_queryset(request, queryset, SimpleNamespace())

    def test_user_membership_scoped_queryset_is_protected(self):
        queryset = self.make_queryset(fields=('id',))
        request = SimpleNamespace(query_params={'_rel': 'not'})
        with self.assertRaises(ValidationError):
            self.backend.filter_queryset(request, queryset, UserQuerysetMixin())

    def test_org_queries_without_rel_are_unchanged(self):
        queryset = self.make_queryset(fields=('org_id',))
        request = SimpleNamespace(query_params={})
        self.assertIs(self.backend.filter_queryset(request, queryset, UserGroupViewSet()),
                      queryset)

    def test_non_org_queries_keep_rel_filter(self):
        for rel in ('not', 'or'):
            with self.subTest(rel=rel):
                queryset = self.make_queryset(fields=('id',))
                request = SimpleNamespace(query_params={'_rel': rel})
                self.backend.filter_queryset(request, queryset, SimpleNamespace())
                self.assertEqual(queryset.query.where.negated, rel == 'not')
                self.assertEqual(queryset.query.where.connector,
                                 'OR' if rel == 'or' else 'AND')
