import { RoleRequest } from '../../role-requests/role-request.model';

export interface AdminRoleRequest extends RoleRequest {
  first_name: string;
  last_name: string;
  email: string;
}