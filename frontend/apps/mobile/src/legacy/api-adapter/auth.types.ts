export type MobileAppRole = 'student' | 'trainer';

export interface MobileUser {
  id: number;
  phone: string;
  name: string;
  role: MobileAppRole;
  avatarUrl: string | null;
  companyId: number | null;
  storeId: number | null;
  isActive: boolean;
}

export interface AuthSession {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
  refreshExpiresIn: number;
  user: MobileUser;
}

export interface MobileAuthGateway {
  login(
    phone: string,
    password: string,
    expectedRole: MobileAppRole,
    remember?: boolean,
  ): Promise<AuthSession>;
  restore(expectedRole: MobileAppRole): Promise<AuthSession | null>;
  getCurrentUser(expectedRole: MobileAppRole): Promise<MobileUser>;
  updateProfile(input: { name: string; avatarUrl: string | null }): Promise<MobileUser>;
  changePassword(currentPassword: string, newPassword: string): Promise<void>;
  logout(expectedRole: MobileAppRole): Promise<void>;
}

export interface AuthGatewayOptions {
  apiBaseUrl: string;
  enableMock: boolean;
  appRole: MobileAppRole;
}
