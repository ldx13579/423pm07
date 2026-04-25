import axios from 'axios';
import { getToken } from '../utils/auth';
import {
  User,
  Archive,
  Vaccine,
  VaccinationPoint,
  TimeSlot,
  Appointment,
  VaccinationRecord,
  LoginRequest,
  RegisterRequest,
  TokenResponse,
  CreateArchiveRequest,
  CreateAppointmentRequest,
  VerifyQRCodeRequest,
  CreateVaccinationRecordRequest,
  AppointmentStatistics,
  PointStatistics,
  VaccineStatistics,
  Questionnaire,
  QuestionnaireResponse,
  CreateQuestionnaireRequest,
  SubmitQuestionnaireRequest,
  ObservationRecord,
  SecondDoseSchedule,
  ImportResult
} from '../types';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

api.interceptors.request.use(
  (config) => {
    const token = getToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (data: LoginRequest): Promise<TokenResponse> =>
    api.post('/auth/login', data).then(res => res.data),
  
  register: (data: RegisterRequest): Promise<User> =>
    api.post('/auth/register', data).then(res => res.data),
  
  getCurrentUser: (): Promise<User> =>
    api.get('/auth/me').then(res => res.data),
};

export const userAPI = {
  getUsers: (params?: { skip?: number; limit?: number }): Promise<User[]> =>
    api.get('/users/', { params }).then(res => res.data),
  
  getUser: (userId: number): Promise<User> =>
    api.get(`/users/${userId}`).then(res => res.data),
  
  updateUser: (userId: number, data: Partial<User>): Promise<User> =>
    api.put(`/users/${userId}`, data).then(res => res.data),
};

export const archiveAPI = {
  createArchive: (data: CreateArchiveRequest): Promise<Archive> =>
    api.post('/archives/', data).then(res => res.data),
  
  getArchives: (): Promise<Archive[]> =>
    api.get('/archives/').then(res => res.data),
  
  getArchive: (archiveId: number): Promise<Archive> =>
    api.get(`/archives/${archiveId}`).then(res => res.data),
  
  updateArchive: (archiveId: number, data: Partial<Archive>): Promise<Archive> =>
    api.put(`/archives/${archiveId}`, data).then(res => res.data),
  
  deleteArchive: (archiveId: number): Promise<void> =>
    api.delete(`/archives/${archiveId}`).then(res => res.data),
};

export const vaccineAPI = {
  getVaccines: (params?: { skip?: number; limit?: number; is_active?: boolean }): Promise<Vaccine[]> =>
    api.get('/vaccines/', { params }).then(res => res.data),
  
  getVaccine: (vaccineId: number): Promise<Vaccine> =>
    api.get(`/vaccines/${vaccineId}`).then(res => res.data),
};

export const pointAPI = {
  getPoints: (params?: { skip?: number; limit?: number; is_active?: boolean }): Promise<VaccinationPoint[]> =>
    api.get('/points/', { params }).then(res => res.data),
  
  getPoint: (pointId: number): Promise<VaccinationPoint> =>
    api.get(`/points/${pointId}`).then(res => res.data),
  
  getTimeSlots: (pointId: number, params?: {
    vaccine_id?: number;
    start_date?: string;
    end_date?: string;
    is_active?: boolean;
  }): Promise<TimeSlot[]> =>
    api.get(`/points/${pointId}/time-slots`, { params }).then(res => res.data),
};

export const appointmentAPI = {
  createAppointment: (data: CreateAppointmentRequest): Promise<Appointment> =>
    api.post('/appointments/', data).then(res => res.data),
  
  getAppointments: (params?: {
    status?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<Appointment[]> =>
    api.get('/appointments/', { params }).then(res => res.data),
  
  getAppointment: (appointmentId: number): Promise<Appointment> =>
    api.get(`/appointments/${appointmentId}`).then(res => res.data),
  
  cancelAppointment: (appointmentId: number): Promise<Appointment> =>
    api.post(`/appointments/${appointmentId}/cancel`).then(res => res.data),
  
  getAllAppointments: (params?: {
    point_id?: number;
    vaccine_id?: number;
    status?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<Appointment[]> =>
    api.get('/appointments/all', { params }).then(res => res.data),
  
  verifyQRCode: (data: VerifyQRCodeRequest): Promise<Appointment> =>
    api.post('/appointments/verify-qr', data).then(res => res.data),
  
  completeVaccination: (data: CreateVaccinationRecordRequest): Promise<VaccinationRecord> =>
    api.post('/appointments/complete', data).then(res => res.data),
};

export const adminAPI = {
  getAppointmentStatistics: (): Promise<AppointmentStatistics> =>
    api.get('/admin/statistics/appointments').then(res => res.data),
  
  getPointStatistics: (params?: { start_date?: string; end_date?: string }): Promise<PointStatistics[]> =>
    api.get('/admin/statistics/points', { params }).then(res => res.data),
  
  getVaccineStatistics: (): Promise<VaccineStatistics[]> =>
    api.get('/admin/statistics/vaccines').then(res => res.data),
  
  getTodayStats: (): Promise<Record<string, any>> =>
    api.get('/admin/today-stats').then(res => res.data),
};

export const questionnaireAPI = {
  createQuestionnaire: (data: CreateQuestionnaireRequest): Promise<Questionnaire> =>
    api.post('/questionnaires/', data).then(res => res.data),
  
  getQuestionnaires: (params?: {
    skip?: number;
    limit?: number;
    vaccine_id?: number;
    status?: string;
  }): Promise<{ total: number; skip: number; limit: number; data: Questionnaire[] }> =>
    api.get('/questionnaires/', { params }).then(res => res.data),
  
  getQuestionnaire: (questionnaireId: number): Promise<Questionnaire> =>
    api.get(`/questionnaires/${questionnaireId}`).then(res => res.data),
  
  getActiveQuestionnaire: (vaccineId: number): Promise<Questionnaire> =>
    api.get(`/questionnaires/vaccine/${vaccineId}/active`).then(res => res.data),
  
  submitQuestionnaire: (data: SubmitQuestionnaireRequest): Promise<QuestionnaireResponse> =>
    api.post('/questionnaires/submit', data).then(res => res.data),
  
  getQuestionnaireResponse: (responseId: number): Promise<QuestionnaireResponse> =>
    api.get(`/questionnaires/response/${responseId}`).then(res => res.data),
  
  getLatestResponse: (archiveId: number, vaccineId?: number): Promise<QuestionnaireResponse> =>
    api.get(`/questionnaires/archive/${archiveId}/latest`, {
      params: vaccineId ? { vaccine_id: vaccineId } : {}
    }).then(res => res.data),
};

export const observationAPI = {
  startObservation: (data: { vaccination_record_id: number; duration_minutes?: number }): Promise<ObservationRecord> =>
    api.post('/observations/start', data).then(res => res.data),
  
  getObservation: (observationId: number): Promise<ObservationRecord> =>
    api.get(`/observations/${observationId}`).then(res => res.data),
  
  getObservationByVaccination: (vaccinationRecordId: number): Promise<ObservationRecord> =>
    api.get(`/observations/vaccination/${vaccinationRecordId}`).then(res => res.data),
  
  completeObservation: (observationId: number, notes?: string): Promise<ObservationRecord> =>
    api.post(`/observations/${observationId}/complete`, null, {
      params: notes ? { notes } : {}
    }).then(res => res.data),
  
  sendReminder: (observationId: number): Promise<ObservationRecord> =>
    api.post(`/observations/${observationId}/remind`).then(res => res.data),
};

export const secondDoseAPI = {
  createFromVaccination: (vaccinationRecordId: number): Promise<SecondDoseSchedule> =>
    api.post('/second-doses/create-from-vaccination', null, {
      params: { vaccination_record_id: vaccinationRecordId }
    }).then(res => res.data),
  
  getSchedules: (params?: {
    skip?: number;
    limit?: number;
    status?: string;
  }): Promise<{ total: number; skip: number; limit: number; data: SecondDoseSchedule[] }> =>
    api.get('/second-doses/', { params }).then(res => res.data),
  
  getMySchedules: (status?: string): Promise<SecondDoseSchedule[]> =>
    api.get('/second-doses/my', { params: status ? { status } : {} }).then(res => res.data),
  
  getSchedule: (scheduleId: number): Promise<SecondDoseSchedule> =>
    api.get(`/second-doses/${scheduleId}`).then(res => res.data),
  
  bookSecondDose: (scheduleId: number, timeSlotId: number): Promise<SecondDoseSchedule> =>
    api.post(`/second-doses/${scheduleId}/book`, null, {
      params: { time_slot_id: timeSlotId }
    }).then(res => res.data),
  
  completeSecondDose: (scheduleId: number): Promise<SecondDoseSchedule> =>
    api.post(`/second-doses/${scheduleId}/complete`).then(res => res.data),
  
  checkReminders: (): Promise<{ message: string }> =>
    api.post('/second-doses/check-reminders').then(res => res.data),
};

export const importAPI = {
  importExcel: (file: File): Promise<ImportResult> => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/import/import-excel', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }).then(res => res.data);
  },
  
  getTemplate: (): Promise<any> =>
    api.post('/import/import-template').then(res => res.data),
};

export default api;
