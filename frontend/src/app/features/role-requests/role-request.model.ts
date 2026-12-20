export type RoleRequestStatus = 'pending' | 'approved' | 'rejected';

export interface RoleRequest {
  id: number;
  user_id: number;
  status: RoleRequestStatus;
  reject_reason: string | null;
  created_at: string;
}