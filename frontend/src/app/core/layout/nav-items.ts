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
  {
    label: 'Zahtev za ulogu autora',
    path: '/role-requests',
    roles: ['angler'],
  },
  {
    label: 'Zahtevi',
    path: '/admin/role-requests',
    roles: ['admin'],
  },
  {
    label: 'Korisnici',
    path: '/admin/users',
    roles: ['admin'],
  },
  {
    label: 'Izveštaj',
    path: '/admin/report',
    roles: ['admin'],
  },
];
