import React, { useEffect, useState } from 'react';
import {
  Table,
  Button,
  Modal,
  Form,
  Input,
  Radio,
  DatePicker,
  message,
  Popconfirm,
  Tag,
  Card,
  Space,
} from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';

import { Archive, CreateArchiveRequest } from '../types';
import { archiveAPI } from '../services/api';

const ArchivesPage: React.FC = () => {
  const [archives, setArchives] = useState<Archive[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingArchive, setEditingArchive] = useState<Archive | null>(null);
  const [form] = Form.useForm();

  const fetchArchives = async () => {
    try {
      setLoading(true);
      const data = await archiveAPI.getArchives();
      setArchives(data);
    } catch (error: any) {
      message.error('获取档案列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchArchives();
  }, []);

  const handleAdd = () => {
    setEditingArchive(null);
    form.resetFields();
    form.setFieldsValue({ gender: 'male', is_primary: archives.length === 0 });
    setModalVisible(true);
  };

  const handleEdit = (record: Archive) => {
    setEditingArchive(record);
    form.setFieldsValue({
      ...record,
      birth_date: record.birth_date ? dayjs(record.birth_date) : null,
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await archiveAPI.deleteArchive(id);
      message.success('删除成功');
      fetchArchives();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '删除失败');
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      const data: CreateArchiveRequest = {
        real_name: values.real_name,
        id_card: values.id_card,
        gender: values.gender,
        birth_date: values.birth_date.format('YYYY-MM-DD'),
        phone: values.phone,
        relation: values.relation,
        address: values.address,
        is_primary: values.is_primary,
      };

      if (editingArchive) {
        await archiveAPI.updateArchive(editingArchive.id, data);
        message.success('更新成功');
      } else {
        await archiveAPI.createArchive(data);
        message.success('创建成功');
      }

      setModalVisible(false);
      fetchArchives();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '操作失败');
    }
  };

  const columns = [
    {
      title: '姓名',
      dataIndex: 'real_name',
      key: 'real_name',
      render: (text: string, record: Archive) => (
        <span>
          {text}
          {record.is_primary && (
            <Tag color="blue" style={{ marginLeft: 8 }}>本人</Tag>
          )}
        </span>
      ),
    },
    {
      title: '身份证号',
      dataIndex: 'id_card',
      key: 'id_card',
      render: (text: string) => text.replace(/(.{6}).*(.{4})/, '$1********$2'),
    },
    {
      title: '性别',
      dataIndex: 'gender',
      key: 'gender',
      render: (text: string) => (text === 'male' ? '男' : '女'),
    },
    {
      title: '出生日期',
      dataIndex: 'birth_date',
      key: 'birth_date',
    },
    {
      title: '与本人关系',
      dataIndex: 'relation',
      key: 'relation',
    },
    {
      title: '联系电话',
      dataIndex: 'phone',
      key: 'phone',
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Archive) => (
        <Space>
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm
            title="确定删除该档案吗？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="接种档案管理"
        extra={
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加档案
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={archives}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      <Modal
        title={editingArchive ? '编辑档案' : '添加档案'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          <Form.Item
            name="real_name"
            label="姓名"
            rules={[{ required: true, message: '请输入姓名' }]}
          >
            <Input placeholder="请输入姓名" />
          </Form.Item>

          <Form.Item
            name="id_card"
            label="身份证号"
            rules={[
              { required: true, message: '请输入身份证号' },
              { pattern: /^\d{17}[\dXx]$/, message: '请输入正确的身份证号' },
            ]}
          >
            <Input placeholder="请输入身份证号" maxLength={18} />
          </Form.Item>

          <Form.Item
            name="gender"
            label="性别"
            rules={[{ required: true, message: '请选择性别' }]}
          >
            <Radio.Group>
              <Radio value="male">男</Radio>
              <Radio value="female">女</Radio>
            </Radio.Group>
          </Form.Item>

          <Form.Item
            name="birth_date"
            label="出生日期"
            rules={[{ required: true, message: '请选择出生日期' }]}
          >
            <DatePicker
              style={{ width: '100%' }}
              disabledDate={(current) => current && current > dayjs().endOf('day')}
              placeholder="请选择出生日期"
            />
          </Form.Item>

          <Form.Item name="phone" label="联系电话">
            <Input placeholder="请输入联系电话" maxLength={11} />
          </Form.Item>

          <Form.Item name="relation" label="与本人关系">
            <Input placeholder="如：本人、配偶、子女、父母等" />
          </Form.Item>

          <Form.Item name="address" label="居住地址">
            <Input.TextArea placeholder="请输入居住地址" rows={2} />
          </Form.Item>

          <Form.Item name="is_primary" label="设为主档案" valuePropName="checked">
            <Radio.Group>
              <Radio value={true}>是</Radio>
              <Radio value={false}>否</Radio>
            </Radio.Group>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default ArchivesPage;
