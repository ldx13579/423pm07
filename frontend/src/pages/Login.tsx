import React, { useState } from 'react';
import { Form, Input, Button, Card, message, Row, Col } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { Link, useNavigate } from 'react-router-dom';

import { authAPI } from '../services/api';
import { saveToken, saveUser } from '../utils/auth';
import { User, LoginRequest } from '../types';

interface LoginPageProps {
  onLogin: (user: User) => void;
}

const LoginPage: React.FC<LoginPageProps> = ({ onLogin }) => {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const onFinish = async (values: LoginRequest) => {
    setLoading(true);
    try {
      const tokenResponse = await authAPI.login(values);
      saveToken(tokenResponse.access_token);
      
      const userResponse = await authAPI.getCurrentUser();
      saveUser(userResponse);
      onLogin(userResponse);
      
      message.success('登录成功！');
      navigate('/');
    } catch (error: any) {
      message.error(error.response?.data?.detail || '登录失败，请检查手机号和密码');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Row justify="center" align="middle" style={{ minHeight: '100vh', background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
      <Col xs={22} sm={16} md={12} lg={8}>
        <Card
          title={
            <div style={{ textAlign: 'center', fontSize: 24 }}>
              💉 社区疫苗预约系统
            </div>
          }
          style={{ boxShadow: '0 4px 12px rgba(0,0,0,0.15)' }}
        >
          <Form
            name="login"
            layout="vertical"
            onFinish={onFinish}
            autoComplete="off"
            size="large"
          >
            <Form.Item
              name="phone"
              label="手机号"
              rules={[
                { required: true, message: '请输入手机号' },
                { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号' }
              ]}
            >
              <Input prefix={<UserOutlined />} placeholder="请输入手机号" maxLength={11} />
            </Form.Item>

            <Form.Item
              name="password"
              label="密码"
              rules={[{ required: true, message: '请输入密码' }]}
            >
              <Input.Password prefix={<LockOutlined />} placeholder="请输入密码" />
            </Form.Item>

            <Form.Item>
              <Button type="primary" htmlType="submit" loading={loading} block>
                登录
              </Button>
            </Form.Item>

            <Form.Item style={{ marginBottom: 0, textAlign: 'center' }}>
              还没有账号？<Link to="/register">立即注册</Link>
            </Form.Item>
          </Form>
          
          <div style={{ marginTop: 16, padding: 12, background: '#f5f5f5', borderRadius: 4, fontSize: 12 }}>
            <strong>测试账号：</strong><br />
            居民：13800138000 / 123456<br />
            管理员：13900139000 / 123456
          </div>
        </Card>
      </Col>
    </Row>
  );
};

export default LoginPage;
