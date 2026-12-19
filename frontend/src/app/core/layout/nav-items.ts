import { UserRole } from '../models/user.model';

export interface NavItem {
  label: string;
  path: string;
  roles?: UserRole[];
  excludes?: string[];
}

export const NAV_ITEMS: NavItem[] = [
  { label: 'Lokacije', path: '/locations', excludes: ['/locations/new'] },
  { label: 'Dodaj lokaciju', path: '/locations/new', roles: ['author'] },
  { label: 'Moji ulovi', path: '/catches/mine' },
];
