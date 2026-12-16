from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch, sentinel

from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView

from common.api.mixin import QuerySetMixin
from users.permissions import UserObjectPermission


class SlugLookupView(QuerySetMixin, GenericAPIView):
    slug_field = 'username'
    permission_classes = [UserObjectPermission]


class TestSlugObjectPermission(TestCase):
    def make_view(self, target, username='admin', actor_superuser=False, action='partial_update'):
        view = SlugLookupView()
        view.action = action
        view.kwargs = {'pk': username}
        view.request = SimpleNamespace(
            user=SimpleNamespace(is_superuser=actor_superuser), authenticators=[]
        )
        view.get_queryset = Mock(return_value=Mock(get=Mock(return_value=target)))
        return view

    def test_non_superuser_cannot_update_or_destroy_superuser_by_slug(self):
        target = SimpleNamespace(is_superuser=True)
        for action in ('update', 'partial_update', 'destroy'):
            with self.subTest(action=action):
                view = self.make_view(target, action=action)
                with self.assertRaises(PermissionDenied):
                    view.get_object()
                view.get_queryset.return_value.get.assert_called_once_with(username='admin')

    def test_slug_lookup_allows_authorized_users(self):
        for target_superuser, actor_superuser in ((False, False), (True, True)):
            with self.subTest(target_superuser=target_superuser):
                target = SimpleNamespace(is_superuser=target_superuser)
                view = self.make_view(target, actor_superuser=actor_superuser)
                self.assertIs(view.get_object(), target)

    def test_uuid_and_numeric_lookups_use_drf_get_object(self):
        view = self.make_view(SimpleNamespace(is_superuser=True))
        with patch.object(GenericAPIView, 'get_object', return_value=sentinel.object) as get_object:
            for pk in ('123', '12345678-1234-1234-1234-123456789abc'):
                with self.subTest(pk=pk):
                    view.kwargs['pk'] = pk
                    self.assertIs(view.get_object(), sentinel.object)
            self.assertEqual(get_object.call_count, 2)
        view.get_queryset.assert_not_called()
