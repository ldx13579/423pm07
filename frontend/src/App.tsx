import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider, App as AntApp, message } from 'antd';
import zhCN from 'antd/locale/zh_CN';

import { getToken, getUser } from './utils/auth';
import { authAPI } from './services/api';
import { User } from './types';

import LoginPage from './pages/Login';
import RegisterPage from './pages/Register';
import MainLayout from './layouts/MainLayout';
import DashboardPage from './pages/Dashboard';
import ArchivesPage from './pages/Archives';
import AppointmentPage from './pages/Appointment';
import MyAppointmentsPage from './pages/MyAppointments';
import AdminDashboard from './pages/admin/Dashboard';
import StaffVerifyPage from './pages/staff/Verify';
import QuestionnairePage from './pages/Questionnaire';
import ObservationPage from './pages/staff/Observation';
import SecondDosePage from './pages/SecondDose';
import ImportPage from './pages/admin/Import';
import QuestionnaireManagementPage from './pages/admin/QuestionnaireManagement';

const App: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = getToken();
      const storedUser = getUser();
      
      if (token && storedUser) {
        try {
          const currentUser = await authAPI.getCurrentUser();
          setUser(currentUser);
        } catch (error) {
          localStorage.removeItem('token');
          localStorage.removeItem('user');
        }
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  const handleLogin = (userData: User) => {
    setUser(userData);
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    message.success('已退出登录');
  };

  if (loading) {
    return <div style={{ textAlign: 'center', padding: '50px' }}>加载中...</div>;
  }

  return (
    <ConfigProvider locale={zhCN}>
      <AntApp>
        <Router>
          <Routes>
            <Route path="/login" element={
              user ? <Navigate to="/" replace /> : <LoginPage onLogin={handleLogin} />
            } />
            <Route path="/register" element={
              user ? <Navigate to="/" replace /> : <RegisterPage />
            } />
            
            <Route path="/" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <DashboardPage user={user} />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/archives" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <ArchivesPage />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/appointment" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <AppointmentPage />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/my-appointments" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <MyAppointmentsPage />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/questionnaire" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <QuestionnairePage />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/second-doses" element={
              user ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <SecondDosePage isAdmin={user.role === 'admin' || user.role === 'staff'} />
                </MainLayout>
              ) : (
                <Navigate to="/login" replace />
              )
            } />
            
            <Route path="/admin" element={
              user && (user.role === 'admin' || user.role === 'staff') ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <AdminDashboard user={user} />
                </MainLayout>
              ) : (
                <Navigate to="/" replace />
              )
            } />
            
            <Route path="/staff/verify" element={
              user && (user.role === 'admin' || user.role === 'staff') ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <StaffVerifyPage />
                </MainLayout>
              ) : (
                <Navigate to="/" replace />
              )
            } />
            
            <Route path="/staff/observation" element={
              user && (user.role === 'admin' || user.role === 'staff') ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <ObservationPage />
                </MainLayout>
              ) : (
                <Navigate to="/" replace />
              )
            } />
            
            <Route path="/admin/import" element={
              user && user.role === 'admin' ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <ImportPage />
                </MainLayout>
              ) : (
                <Navigate to="/" replace />
              )
            } />
            
            <Route path="/admin/questionnaires" element={
              user && user.role === 'admin' ? (
                <MainLayout user={user} onLogout={handleLogout}>
                  <QuestionnaireManagementPage />
                </MainLayout>
              ) : (
                <Navigate to="/" replace />
              )
            } />
            
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Router>
      </AntApp>
    </ConfigProvider>
  );
};

export default App;
