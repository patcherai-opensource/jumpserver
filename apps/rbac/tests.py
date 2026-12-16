from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from .api.role import OrgRoleViewSet
from .models import Role, SystemRoleBinding
from .serializers import OrgRoleSerializer


class OrgRoleSerializerTests(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name='org role', scope=Role.Scope.org)
        content_type = ContentType.objects.get_for_model(
            SystemRoleBinding, for_concrete_model=False
        )
        self.system_permission, _ = Permission.objects.get_or_create(
            content_type=content_type, codename='add_systemrolebinding',
            defaults={'name': 'Can add system role binding'}
        )

    def test_patch_cannot_change_scope_with_system_permission(self):
        self.assertIs(OrgRoleViewSet.serializer_classes['default'], OrgRoleSerializer)
        serializer = OrgRoleSerializer(
            self.role, data={
                'scope': Role.Scope.system,
                'permissions': [self.system_permission.pk],
            }, partial=True
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('scope', serializer.errors)
        self.role.refresh_from_db()
        self.assertEqual(self.role.scope, Role.Scope.org)
        self.assertFalse(self.role.permissions.exists())

    def test_patch_without_scope_keeps_org_scope(self):
        serializer = OrgRoleSerializer(
            self.role, data={'name': 'renamed org role'}, partial=True
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.role.refresh_from_db()
        self.assertEqual(self.role.scope, Role.Scope.org)
        self.assertEqual(self.role.name, 'renamed org role')

    def test_create_defaults_to_org_scope_and_rejects_system_scope(self):
        serializer = OrgRoleSerializer(data={'name': 'new org role'})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.save().scope, Role.Scope.org)

        serializer = OrgRoleSerializer(data={
            'name': 'system role', 'scope': Role.Scope.system,
            'permissions': [self.system_permission.pk],
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn('scope', serializer.errors)


# Create your tests here.

# TODO: Model
# 用户             User
# 角色             Role
# 权限             Permission
# 用户-角色 关系    RoleBinding
# 角色-权限 关系    Role


# TODO:
#  1. 创建用户、邀请用户 (给用户添加角色)
#  2. 创建角色 (创建角色并指定权限集)
#  3. APIView 控制用户访问权限 (获取用户访问API行为的codename，获取用户角色-权限，判断是否包含)
#  4. 获取权限集 (分类获取 scope: system、org、app)
#  5. 定义权限位 (整理所有权限位并分类，同时在Model中重新定义权限名称)
#  7. 添加内置角色
#  6. 修改用户Model/Serializer/API，删除旧role字段，关联新role
#  8. 权限位名称翻译 (整理一个dict，key为codename，value为翻译)
#  9. 修改用户-组织关联的角色，修改表结构
#  10. 前端获取所有权限，给每个按钮添加对应的权限控制指令
