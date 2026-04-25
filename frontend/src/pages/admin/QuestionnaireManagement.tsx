import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  message,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  InputNumber,
  Popconfirm,
  Row,
  Col,
  Descriptions,
  Divider,
  Radio
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  EyeOutlined,
  ReloadOutlined,
  QuestionCircleOutlined
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';

import { questionnaireAPI, vaccineAPI } from '../services/api';
import { Questionnaire, Question, QuestionnaireStatus, QuestionType, RiskLevel, CreateQuestionnaireRequest, CreateQuestionRequest } from '../types';

const { TextArea } = Input;
const { Option } = Select;

const QuestionnaireManagementPage: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [questionnaires, setQuestionnaires] = useState<Questionnaire[]>([]);
  const [vaccines, setVaccines] = useState<Vaccine[]>([]);
  const [selectedQuestionnaire, setSelectedQuestionnaire] = useState<Questionnaire | null>(null);
  const [createVisible, setCreateVisible] = useState(false);
  const [detailVisible, setDetailVisible] = useState(false);
  const [questions, setQuestions] = useState<CreateQuestionRequest[]>([]);
  const [form] = Form.useForm();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [questionnairesResult, vaccinesData] = await Promise.all([
        questionnaireAPI.getQuestionnaires({ limit: 100 }),
        vaccineAPI.getVaccines({ is_active: true }),
      ]);
      setQuestionnaires(questionnairesResult.data);
      setVaccines(vaccinesData);
    } catch (error: any) {
      message.error(error.response?.data?.detail || '加载数据失败');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status: QuestionnaireStatus) => {
    const statusMap: Record<QuestionnaireStatus, { color: string; text: string }> = {
      draft: { color: 'default', text: '草稿' },
      active: { color: 'success', text: '启用' },
      inactive: { color: 'default', text: '停用' },
    };
    const info = statusMap[status] || { color: 'default', text: status };
    return <Tag color={info.color}>{info.text}</Tag>;
  };

  const getQuestionTypeText = (type: QuestionType) => {
    const typeMap: Record<QuestionType, string> = {
      single_choice: '单选题',
      multiple_choice: '多选题',
      boolean: '是/否',
      text: '填空题',
    };
    return typeMap[type] || type;
  };

  const getRiskLevelText = (level: RiskLevel) => {
    const levelMap: Record<RiskLevel, { text: string; color: string }> = {
      low: { text: '低风险', color: 'green' },
      medium: { text: '中风险', color: 'orange' },
      high: { text: '高风险', color: 'red' },
    };
    return levelMap[level] || { text: level, color: 'default' };
  };

  const handleViewDetail = (record: Questionnaire) => {
    setSelectedQuestionnaire(record);
    setDetailVisible(true);
  };

  const handleOpenCreate = () => {
    form.resetFields();
    setQuestions([{
      question_text: '',
      question_type: 'boolean',
      is_contraindication: false,
      risk_level: 'low',
      order: 1,
      is_required: true,
    }]);
    setCreateVisible(true);
  };

  const addQuestion = () => {
    setQuestions([
      ...questions,
      {
        question_text: '',
        question_type: 'boolean',
        is_contraindication: false,
        risk_level: 'low',
        order: questions.length + 1,
        is_required: true,
      },
    ]);
  };

  const removeQuestion = (index: number) => {
    if (questions.length <= 1) {
      message.warning('至少需要一个问题');
      return;
    }
    const newQuestions = questions.filter((_, idx) => idx !== index);
    setQuestions(newQuestions.map((q, idx) => ({ ...q, order: idx + 1 })));
  };

  const updateQuestion = (index: number, field: string, value: any) => {
    const newQuestions = [...questions];
    (newQuestions[index] as any)[field] = value;
    setQuestions(newQuestions);
  };

  const handleCreateQuestionnaire = async (values: any) => {
    if (questions.length === 0) {
      message.error('请至少添加一个问题');
      return;
    }

    const validQuestions = questions.filter(q => q.question_text.trim());
    if (validQuestions.length === 0) {
      message.error('请填写问题内容');
      return;
    }

    const request: CreateQuestionnaireRequest = {
      name: values.name,
      description: values.description,
      vaccine_id: values.vaccine_id || undefined,
      status: values.status,
      version: values.version,
      questions: validQuestions,
    };

    setLoading(true);
    try {
      await questionnaireAPI.createQuestionnaire(request);
      message.success('问卷创建成功');
      setCreateVisible(false);
      loadData();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败');
    } finally {
      setLoading(false);
    }
  };

  const columns: ColumnsType<Questionnaire> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '问卷名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '关联疫苗',
      dataIndex: 'vaccine_id',
      key: 'vaccine_id',
      render: (vaccineId) => {
        if (!vaccineId) return <Tag>通用</Tag>;
        const vaccine = vaccines.find(v => v.id === vaccineId);
        return vaccine ? <Tag color="blue">{vaccine.name}</Tag> : <Tag>{vaccineId}</Tag>;
      },
    },
    {
      title: '版本',
      dataIndex: 'version',
      key: 'version',
      width: 80,
    },
    {
      title: '问题数',
      key: 'question_count',
      render: (_, record) => record.questions?.length || 0,
      width: 80,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => getStatusBadge(status),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => handleViewDetail(record)}
          >
            查看
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title={
          <Space>
            <QuestionCircleOutlined />
            <span>问卷管理</span>
          </Space>
        }
        extra={
          <Space>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={handleOpenCreate}
            >
              新建问卷
            </Button>
            <Button
              icon={<ReloadOutlined />}
              onClick={loadData}
              loading={loading}
            >
              刷新
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={questionnaires}
          rowKey="id"
          loading={loading}
          pagination={{
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      <Modal
        title="新建问卷"
        open={createVisible}
        onCancel={() => setCreateVisible(false)}
        footer={null}
        width={900}
      >
        <Form form={form} layout="vertical" onFinish={handleCreateQuestionnaire}>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="问卷名称"
                name="name"
                rules={[{ required: true, message: '请输入问卷名称' }]}
              >
                <Input placeholder="例如：新冠疫苗接种禁忌自评问卷" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item
                label="关联疫苗"
                name="vaccine_id"
              >
                <Select placeholder="选择疫苗（不选为通用问卷）" allowClear>
                  {vaccines.map(v => (
                    <Option key={v.id} value={v.id}>{v.name}</Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col span={3}>
              <Form.Item
                label="版本"
                name="version"
                initialValue={1}
              >
                <InputNumber min={1} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={3}>
              <Form.Item
                label="状态"
                name="status"
                initialValue="draft"
              >
                <Select>
                  <Option value="draft">草稿</Option>
                  <Option value="active">启用</Option>
                  <Option value="inactive">停用</Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Form.Item label="问卷说明" name="description">
            <TextArea rows={3} placeholder="问卷说明..." />
          </Form.Item>

          <Divider>
            <Space>
              <QuestionCircleOutlined />
              <span>问题列表</span>
            </Space>
          </Divider>

          {questions.map((question, index) => (
            <Card
              key={index}
              size="small"
              title={`问题 ${index + 1}`}
              extra={
                <Popconfirm
                  title="确定删除这个问题吗？"
                  onConfirm={() => removeQuestion(index)}
                  okText="确定"
                  cancelText="取消"
                >
                  <Button type="text" danger icon={<DeleteOutlined />} size="small" />
                </Popconfirm>
              }
              style={{ marginBottom: 16 }}
            >
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item label="问题内容" style={{ marginBottom: 0 }}>
                    <Input
                      value={question.question_text}
                      onChange={(e) => updateQuestion(index, 'question_text', e.target.value)}
                      placeholder="请输入问题内容"
                    />
                  </Form.Item>
                </Col>
                <Col span={4}>
                  <Form.Item label="问题类型" style={{ marginBottom: 0 }}>
                    <Select
                      value={question.question_type}
                      onChange={(value) => updateQuestion(index, 'question_type', value)}
                      style={{ width: '100%' }}
                    >
                      <Option value="boolean">是/否</Option>
                      <Option value="single_choice">单选</Option>
                      <Option value="multiple_choice">多选</Option>
                      <Option value="text">填空</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={4}>
                  <Form.Item label="是否必填" style={{ marginBottom: 0 }}>
                    <Switch
                      checked={question.is_required}
                      onChange={(checked) => updateQuestion(index, 'is_required', checked)}
                    />
                  </Form.Item>
                </Col>
                <Col span={4}>
                  <Form.Item label="排序" style={{ marginBottom: 0 }}>
                    <InputNumber
                      min={1}
                      value={question.order}
                      onChange={(value) => updateQuestion(index, 'order', value || 1)}
                      style={{ width: '100%' }}
                    />
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16} style={{ marginTop: 12 }}>
                <Col span={6}>
                  <Form.Item label="是否禁忌" style={{ marginBottom: 0 }}>
                    <Switch
                      checked={question.is_contraindication}
                      onChange={(checked) => updateQuestion(index, 'is_contraindication', checked)}
                    />
                    <Tag color="orange" style={{ marginLeft: 8 }}>是=禁忌</Tag>
                  </Form.Item>
                </Col>
                <Col span={6}>
                  <Form.Item label="风险等级" style={{ marginBottom: 0 }}>
                    <Select
                      value={question.risk_level}
                      onChange={(value) => updateQuestion(index, 'risk_level', value)}
                      style={{ width: '100%' }}
                    >
                      <Option value="low">低风险</Option>
                      <Option value="medium">中风险</Option>
                      <Option value="high">高风险</Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item label="禁忌提示" style={{ marginBottom: 0 }}>
                    <Input
                      value={question.contraindication_note || ''}
                      onChange={(e) => updateQuestion(index, 'contraindication_note', e.target.value)}
                      placeholder="选择'是'时显示的提示"
                    />
                  </Form.Item>
                </Col>
              </Row>

              {(question.question_type === 'single_choice' || question.question_type === 'multiple_choice') && (
                <Row gutter={16} style={{ marginTop: 12 }}>
                  <Col span={18}>
                    <Form.Item label="选项（用逗号分隔）" style={{ marginBottom: 0 }}>
                      <Input
                        value={(question.options || []).join(', ')}
                        onChange={(e) => updateQuestion(index, 'options', e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
                        placeholder="例如：是, 否, 不确定"
                      />
                    </Form.Item>
                  </Col>
                  <Col span={6}>
                    <Form.Item label="正确答案（禁忌值）" style={{ marginBottom: 0 }}>
                      <Input
                        value={question.correct_answer || ''}
                        onChange={(e) => updateQuestion(index, 'correct_answer', e.target.value)}
                        placeholder="选择哪个答案是禁忌"
                      />
                    </Form.Item>
                  </Col>
                </Row>
              )}
            </Card>
          ))}

          <Button
            type="dashed"
            icon={<PlusOutlined />}
            onClick={addQuestion}
            block
            style={{ marginBottom: 16 }}
          >
            添加问题
          </Button>

          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setCreateVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit" loading={loading}>
                创建问卷
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="问卷详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={800}
      >
        {selectedQuestionnaire && (
          <div>
            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="问卷名称">{selectedQuestionnaire.name}</Descriptions.Item>
              <Descriptions.Item label="状态">
                {getStatusBadge(selectedQuestionnaire.status)}
              </Descriptions.Item>
              <Descriptions.Item label="关联疫苗">
                {selectedQuestionnaire.vaccine_id
                  ? vaccines.find(v => v.id === selectedQuestionnaire.vaccine_id)?.name || '通用'
                  : '通用'
                }
              </Descriptions.Item>
              <Descriptions.Item label="版本">{selectedQuestionnaire.version}</Descriptions.Item>
              {selectedQuestionnaire.description && (
                <Descriptions.Item label="问卷说明" span={2}>
                  {selectedQuestionnaire.description}
                </Descriptions.Item>
              )}
            </Descriptions>

            <Divider>
              <Space>
                <QuestionCircleOutlined />
                <span>问题列表</span>
              </Space>
            </Divider>

            {(selectedQuestionnaire.questions || [])
              .sort((a, b) => a.order - b.order)
              .map((question, index) => (
                <Card key={question.id} size="small" style={{ marginBottom: 12 }}>
                  <Row justify="space-between" align="middle">
                    <Col>
                      <Text strong>
                        {index + 1}. {question.question_text}
                      </Text>
                      {question.is_required && <Text type="danger"> *</Text>}
                    </Col>
                    <Col>
                      <Space>
                        <Tag>{getQuestionTypeText(question.question_type)}</Tag>
                        {question.is_contraindication && (
                          <Tag color={getRiskLevelText(question.risk_level).color}>
                            {getRiskLevelText(question.risk_level).text}
                          </Tag>
                        )}
                      </Space>
                    </Col>
                  </Row>
                  {question.options && question.options.length > 0 && (
                    <div style={{ marginTop: 8 }}>
                      <Text type="secondary">选项：</Text>
                      <Space>
                        {question.options.map((opt, idx) => (
                          <Tag key={idx}>{opt}</Tag>
                        ))}
                      </Space>
                    </div>
                  )}
                  {question.contraindication_note && (
                    <Alert
                      message={question.contraindication_note}
                      type="warning"
                      showIcon
                      style={{ marginTop: 8 }}
                      size="small"
                    />
                  )}
                </Card>
              ))}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default QuestionnaireManagementPage;
