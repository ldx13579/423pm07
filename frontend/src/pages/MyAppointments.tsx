import React, { useEffect, useState } from 'react';
import {
  Card,
  Table,
  Tag,
  Button,
  Modal,
  message,
  Popconfirm,
  Select,
  DatePicker,
  Space,
} from 'antd';
import { EyeOutlined, CloseCircleOutlined, QrcodeOutlined } from '@ant-design/icons';
import { QRCodeSVG } from 'qrcode.react';
import dayjs from 'dayjs';

import { Appointment } from '../types';
import { appointmentAPI } from '../services/api';

const { RangePicker } = DatePicker;
const { Option } = Select;

const MyAppointmentsPage: React.FC = () => {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState<{
    status?: string;
    start_date?: string;
    end_date?: string;
  }>({});
  const [qrModalVisible, setQrModalVisible] = useState(false);
  const [selectedAppointment, setSelectedAppointment] = useState<Appointment | null>(null);

  const fetchAppointments = async () => {
    try {
      setLoading(true);
      const data = await appointmentAPI.getAppointments(filters);
      setAppointments(data);
    } catch (error: any) {
      message.error('获取预约列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAppointments();
  }, [filters]);

  const getStatusText = (status: string) => {
    const statusMap: Record<string, string> = {
      pending: '待确认',
      confirmed: '已确认',
      completed: '已完成',
      cancelled: '已取消',
      expired: '已过期',
    };
    return statusMap[status] || status;
  };

  const getStatusColor = (status: string) => {
    const colorMap: Record<string, string> = {
      pending: 'orange',
      confirmed: 'blue',
      completed: 'green',
      cancelled: 'default',
      expired: 'red',
    };
    return colorMap[status] || 'default';
  };

  const handleCancel = async (id: number) => {
    try {
      await appointmentAPI.cancelAppointment(id);
      message.success('取消成功');
      fetchAppointments();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '取消失败');
    }
  };

  const showQRCode = (record: Appointment) => {
    setSelectedAppointment(record);
    setQrModalVisible(true);
  };

  const columns = [
    {
      title: '预约编号',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '接种人',
      key: 'archive_name',
      render: (_: any, record: Appointment) => record.archive?.real_name || '-',
    },
    {
      title: '疫苗',
      key: 'vaccine_name',
      render: (_: any, record: Appointment) => record.vaccine?.name || '-',
    },
    {
      title: '接种点',
      key: 'point_name',
      render: (_: any, record: Appointment) => record.point?.name || '-',
    },
    {
      title: '接种日期',
      dataIndex: 'appointment_date',
      key: 'appointment_date',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{getStatusText(status)}</Tag>
      ),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Appointment) => (
        <Space>
          {(record.status === 'pending' || record.status === 'confirmed') && (
            <Button
              type="link"
              icon={<QrcodeOutlined />}
              onClick={() => showQRCode(record)}
            >
              预约码
            </Button>
          )}
          {(record.status === 'pending' || record.status === 'confirmed') && (
            <Popconfirm
              title="确定取消该预约吗？"
              onConfirm={() => handleCancel(record.id)}
              okText="确定"
              cancelText="取消"
            >
              <Button type="link" danger icon={<CloseCircleOutlined />}>
                取消
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="我的预约"
        extra={
          <Space>
            <Select
              placeholder="筛选状态"
              allowClear
              style={{ width: 120 }}
              onChange={(value) =>
                setFilters((prev) => ({ ...prev, status: value || undefined }))
              }
            >
              <Option value="pending">待确认</Option>
              <Option value="confirmed">已确认</Option>
              <Option value="completed">已完成</Option>
              <Option value="cancelled">已取消</Option>
            </Select>
            <RangePicker
              style={{ width: 260 }}
              onChange={(dates) => {
                if (dates && dates[0] && dates[1]) {
                  setFilters((prev) => ({
                    ...prev,
                    start_date: dates[0].format('YYYY-MM-DD'),
                    end_date: dates[1].format('YYYY-MM-DD'),
                  }));
                } else {
                  setFilters((prev) => ({
                    ...prev,
                    start_date: undefined,
                    end_date: undefined,
                  }));
                }
              }}
            />
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={appointments}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      <Modal
        title="预约二维码"
        open={qrModalVisible}
        onCancel={() => setQrModalVisible(false)}
        footer={null}
        width={400}
      >
        {selectedAppointment && (
          <div style={{ textAlign: 'center' }}>
            <div style={{ marginBottom: 16 }}>
              <QRCodeSVG
                value={selectedAppointment.qr_code || ''}
                size={200}
                level="H"
                includeMargin={true}
              />
            </div>
            <div style={{ marginBottom: 8, fontWeight: 'bold' }}>
              预约码：{selectedAppointment.qr_code}
            </div>
            <div style={{ color: '#666', fontSize: 14 }}>
              <div>疫苗：{selectedAppointment.vaccine?.name}</div>
              <div>接种点：{selectedAppointment.point?.name}</div>
              <div>日期：{selectedAppointment.appointment_date}</div>
            </div>
            <div style={{ marginTop: 16, padding: 12, background: '#f5f5f5', borderRadius: 4, fontSize: 12, color: '#999' }}>
              请在接种当天出示此二维码给工作人员扫码核销
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default MyAppointmentsPage;
