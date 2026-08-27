import type { AuthSession, MobileAppRole, MobileAuthGateway, MobileUser } from './auth.types';

const users: Record<MobileAppRole, MobileUser> = {
  student: {
    id: 4,
    phone: '13800000004',
    name: '李学员',
    role: 'student',
    avatarUrl: null,
    companyId: 1,
    storeId: 1,
    isActive: true,
  },
  trainer: {
    id: 3,
    phone: '13800000003',
    name: '张教练',
    role: 'trainer',
    avatarUrl: null,
    companyId: 1,
    storeId: 1,
    isActive: true,
  },
};

export function createMockAuthGateway(): MobileAuthGateway {
  let session: AuthSession | null = null;

  return {
    async login(_phone, _password, expectedRole) {
      session = {
        accessToken: 'mock-access-token',
        refreshToken: 'mock-refresh-token',
        expiresIn: 1800,
        refreshExpiresIn: 604800,
        user: users[expectedRole],
      };
      return session;
    },

    async restore(expectedRole) {
      return session?.user.role === expectedRole ? session : null;
    },

    async getCurrentUser(expectedRole) {
      return session?.user ?? users[expectedRole];
    },

    async updateProfile(input) {
      const role = session?.user.role ?? 'student';
      users[role] = {
        ...(session?.user ?? users[role]),
        name: input.name,
        avatarUrl: input.avatarUrl,
      };
      if (session) session = { ...session, user: users[role] };
      return users[role];
    },

    async changePassword(currentPassword, newPassword) {
      if (currentPassword !== '12345678') {
        throw new Error('当前密码不正确');
      }
      if (newPassword.length < 8) {
        throw new Error('新密码至少需要 8 位');
      }
    },

    async logout(_expectedRole) {
      session = null;
    },
  };
}
