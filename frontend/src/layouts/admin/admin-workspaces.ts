import type { UserRole } from '@/generated/enums';

export type AdminWorkspaceRole = Extract<
  UserRole,
  'super_admin' | 'company_admin' | 'store_manager'
>;

export interface AdminWorkspaceTheme {
  role: AdminWorkspaceRole;
  brand: string;
  title: string;
  scope: string;
  badge: string;
  accent: string;
  accentStrong: string;
  accentSoft: string;
  sidebar: string;
  sidebarText: string;
}

export const ADMIN_WORKSPACES: Record<AdminWorkspaceRole, AdminWorkspaceTheme> = {
  super_admin: {
    role: 'super_admin',
    brand: '瑜悦练 · 平台总控',
    title: '平台运营中心',
    scope: '全平台视角',
    badge: 'PLATFORM',
    accent: '#65558f',
    accentStrong: '#443066',
    accentSoft: '#f2eef9',
    sidebar: '#f8f6fb',
    sidebarText: '#352b48',
  },
  company_admin: {
    role: 'company_admin',
    brand: '瑜悦练 · 企业运营',
    title: '公司管理中心',
    scope: '本公司视角',
    badge: 'COMPANY',
    accent: '#247b72',
    accentStrong: '#15574f',
    accentSoft: '#e9f6f3',
    sidebar: '#f2f8f6',
    sidebarText: '#173f38',
  },
  store_manager: {
    role: 'store_manager',
    brand: '瑜悦练 · 门店工作台',
    title: '门店经营中心',
    scope: '本门店视角',
    badge: 'STORE',
    accent: '#d7470b',
    accentStrong: '#a93608',
    accentSoft: '#fff1e8',
    sidebar: '#fffaf6',
    sidebarText: '#4f2a1c',
  },
};

export function resolveAdminWorkspace(role?: string): AdminWorkspaceTheme {
  if (role === 'super_admin' || role === 'company_admin' || role === 'store_manager') {
    return ADMIN_WORKSPACES[role];
  }
  return ADMIN_WORKSPACES.store_manager;
}
