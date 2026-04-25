export interface User {
  id: number;
  phone: string;
  real_name: string;
  id_card: string | null;
  gender: 'male' | 'female';
  birth_date: string | null;
  role: 'resident' | 'staff' | 'admin';
  is_active: boolean;
  created_at: string;
}

export interface Archive {
  id: number;
  creator_id: number;
  real_name: string;
  id_card: string;
  gender: 'male' | 'female';
  birth_date: string;
  phone: string | null;
  relation: string;
  address: string | null;
  is_primary: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface Vaccine {
  id: number;
  name: string;
  manufacturer: string | null;
  dosage: string | null;
  total_stock: number;
  used_stock: number;
  min_age: number;
  max_age: number | null;
  applicable_gender: 'male' | 'female' | null;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface VaccinationPoint {
  id: number;
  name: string;
  address: string;
  contact_phone: string | null;
  description: string | null;
  latitude: number | null;
  longitude: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface TimeSlot {
  id: number;
  vaccine_id: number;
  point_id: number;
  date: string;
  start_time: string;
  end_time: string;
  max_capacity: number;
  current_count: number;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
  vaccine?: Vaccine;
  point?: VaccinationPoint;
}

export type AppointmentStatus = 'pending' | 'confirmed' | 'completed' | 'cancelled' | 'expired';

export interface Appointment {
  id: number;
  user_id: number;
  archive_id: number;
  vaccine_id: number;
  point_id: number;
  time_slot_id: number;
  appointment_date: string;
  qr_code: string | null;
  status: AppointmentStatus;
  reminder_sent_1d: boolean;
  reminder_sent_0d: boolean;
  created_at: string;
  updated_at: string | null;
  archive?: Archive;
  vaccine?: Vaccine;
  point?: VaccinationPoint;
}

export interface VaccinationRecord {
  id: number;
  appointment_id: number;
  vaccine_id: number;
  operator_id: number | null;
  vaccine_batch: string;
  vaccination_site: string;
  notes: string | null;
  vaccinated_at: string;
  created_at: string;
}

export interface LoginRequest {
  phone: string;
  password: string;
}

export interface RegisterRequest {
  phone: string;
  password: string;
  real_name: string;
  id_card?: string;
  gender?: 'male' | 'female';
  birth_date?: string;
  role?: 'resident' | 'staff' | 'admin';
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface CreateArchiveRequest {
  real_name: string;
  id_card: string;
  gender: 'male' | 'female';
  birth_date: string;
  phone?: string;
  relation?: string;
  address?: string;
  is_primary?: boolean;
}

export interface CreateAppointmentRequest {
  archive_id: number;
  vaccine_id: number;
  point_id: number;
  time_slot_id: number;
}

export interface VerifyQRCodeRequest {
  qr_code: string;
}

export interface CreateVaccinationRecordRequest {
  appointment_id: number;
  vaccine_batch: string;
  vaccination_site: string;
  notes?: string;
}

export interface AppointmentStatistics {
  total_appointments: number;
  pending_appointments: number;
  completed_appointments: number;
  cancelled_appointments: number;
}

export interface PointStatistics {
  point_id: number;
  point_name: string;
  total_capacity: number;
  booked_count: number;
  remaining_count: number;
  reservation_rate: number;
}

export interface VaccineStatistics {
  vaccine_id: number;
  vaccine_name: string;
  total_stock: number;
  used_stock: number;
  remaining_stock: number;
}

export type QuestionnaireStatus = 'draft' | 'active' | 'inactive';
export type QuestionType = 'single_choice' | 'multiple_choice' | 'boolean' | 'text';
export type RiskLevel = 'low' | 'medium' | 'high';

export interface Question {
  id: number;
  questionnaire_id: number;
  question_text: string;
  question_type: QuestionType;
  options: string[] | null;
  is_contraindication: boolean;
  risk_level: RiskLevel;
  contraindication_note: string | null;
  correct_answer: string | null;
  order: number;
  is_required: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface Questionnaire {
  id: number;
  name: string;
  description: string | null;
  vaccine_id: number | null;
  status: QuestionnaireStatus;
  version: number;
  questions: Question[];
  created_at: string;
  updated_at: string | null;
}

export interface QuestionAnswer {
  id: number;
  response_id: number;
  question_id: number;
  answer_text: string;
  is_contraindication: boolean;
  risk_level: RiskLevel;
  created_at: string;
}

export interface QuestionnaireResponse {
  id: number;
  questionnaire_id: number;
  archive_id: number;
  user_id: number;
  appointment_id: number | null;
  overall_risk: RiskLevel;
  is_eligible: boolean;
  recommendation: string | null;
  created_at: string;
  answers: QuestionAnswer[];
}

export interface ObservationRecord {
  id: number;
  vaccination_record_id: number;
  start_time: string;
  end_time: string | null;
  duration_minutes: number;
  is_completed: boolean;
  reminder_sent: boolean;
  notes: string | null;
  remaining_seconds: number;
  created_at: string;
  updated_at: string | null;
}

export interface SecondDoseSchedule {
  id: number;
  first_vaccination_id: number;
  second_vaccination_id: number | null;
  archive_id: number;
  vaccine_id: number;
  recommended_date: string;
  actual_date: string | null;
  interval_days: number;
  status: 'pending' | 'booked' | 'completed' | 'cancelled';
  appointment_id: number | null;
  reminder_sent_7d: boolean;
  reminder_sent_3d: boolean;
  reminder_sent_1d: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface ImportResult {
  total: number;
  success: number;
  failed: number;
  errors: string[];
  imported_ids: number[];
}

export interface CreateQuestionRequest {
  question_text: string;
  question_type: QuestionType;
  options?: string[];
  is_contraindication?: boolean;
  risk_level?: RiskLevel;
  contraindication_note?: string;
  correct_answer?: string;
  order?: number;
  is_required?: boolean;
}

export interface CreateQuestionnaireRequest {
  name: string;
  description?: string;
  vaccine_id?: number;
  status?: QuestionnaireStatus;
  version?: number;
  questions: CreateQuestionRequest[];
}

export interface SubmitQuestionnaireAnswer {
  question_id: number;
  answer_text: string;
}

export interface SubmitQuestionnaireRequest {
  questionnaire_id: number;
  archive_id: number;
  appointment_id?: number;
  answers: SubmitQuestionnaireAnswer[];
}
