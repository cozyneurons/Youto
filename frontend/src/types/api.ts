/** A structured error: `detail: { code, message }` (plus `feature` for guest_limit). */
export interface ApiErrorDetail {
  code: string;
  message: string;
  feature?: string;
}

export interface ApiError {
  detail: string | ApiErrorDetail;
}

export interface ApiResponse<T> {
  data: T;
  status: number;
}
