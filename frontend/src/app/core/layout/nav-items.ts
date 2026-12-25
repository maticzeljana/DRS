import { UserRole } from '../models/user.model';

export interface NavItem {
  label: string;
  path: string;
  roles?: UserRole[];
  excludes?: string[];
  /** Stavke sa ovom oznakom idu u padajući meni „Administracija“. */
  admin?: boolean;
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
    admin: true,
  },
  {
    label: 'Korisnici',
    path: '/admin/users',
    roles: ['admin'],
    admin: true,
  },
  {
    label: 'Statistika',
    path: '/admin/statistics',
    roles: ['admin'],
    admin: true,
  },
  {
    label: 'Izveštaj',
    path: '/admin/report',
    roles: ['admin'],
    admin: true,
  },
];
