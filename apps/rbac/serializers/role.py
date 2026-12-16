from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from common.serializers.fields import LabeledChoiceField
from users.models import User
from ..models import Role

__all__ = ['RoleSerializer', 'OrgRoleSerializer', 'RoleUserSerializer']


class RoleSerializer(serializers.ModelSerializer):
    scope = LabeledChoiceField(choices=Role.Scope.choices, label=_("Scope"))

    class Meta:
        model = Role
        fields_mini = ['id', 'name', 'display_name', 'scope']
        read_only_fields = [
            'users_amount', 'builtin',
            'date_created', 'date_updated',
            'created_by', 'updated_by',
        ]
        fields = fields_mini + read_only_fields + [
            'comment', 'permissions'
        ]
        extra_kwargs = {
            'permissions': {'write_only': True},
            'users_amount': {'label': _('Users amount')},
            'display_name': {'label': _('Name')}
        }
        fields_unexport = ['permissions']


class OrgRoleSerializer(RoleSerializer):
    scope = LabeledChoiceField(
        choices=Role.Scope.choices, label=_("Scope"), default=Role.Scope.org
    )

    def validate(self, attrs):
        attrs.setdefault('scope', Role.Scope.org)
        if attrs['scope'] != Role.Scope.org:
            raise serializers.ValidationError({
                'scope': _('Organization roles must use org scope.')
            })
        return attrs


class RoleUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'name', 'username']
