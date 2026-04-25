import React, { useState } from 'react';
import {
  Card,
  Upload,
  Button,
  Space,
  message,
  Descriptions,
  Alert,
  Table,
  Tag,
  Typography,
  Divider,
  Collapse
} from 'antd';
import {
  UploadOutlined,
  DownloadOutlined,
  InboxOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  WarningOutlined,
  FileExcelOutlined
} from '@ant-design/icons';
import type { UploadProps } from 'antd';

import { importAPI } from '../services/api';
import { ImportResult } from '../types';

const { Dragger } = Upload;
const { Title, Text } = Typography;
const { Panel } = Collapse;

const ImportPage: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [templateInfo, setTemplateInfo] = useState<any>(null);

  const handleUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options;
    
    setLoading(true);
    setResult(null);
    
    try {
      const resultData = await importAPI.importExcel(file as File);
      setResult(resultData);
      
      if (resultData.failed === 0) {
        message.success(`成功导入 ${resultData.success} 条记录`);
      } else {
        message.warning(`导入完成: 成功 ${resultData.success} 条, 失败 ${resultData.failed} 条`);
      }
      
      onSuccess?.(resultData);
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || '导入失败';
      message.error(errorMsg);
      onError?.(error);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadTemplate = async () => {
    try {
      const info = await importAPI.getTemplate();
      setTemplateInfo(info);
    } catch (error: any) {
      message.error(error.response?.data?.detail || '获取模板信息失败');
    }
  };

  const uploadProps: UploadProps = {
    name: 'file',
    customRequest: handleUpload,
    accept: '.xlsx,.xls',
    showUploadList: false,
    disabled: loading,
  };

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Card
        title={
          <Space>
            <FileExcelOutlined />
            <span>批量导入接种数据</span>
          </Space>
        }
      >
        <Alert
          message="功能说明"
          description="通过上传Excel表格批量记录已接种人员信息，用于补录或迁移历史数据。系统会自动识别身份证号，如不存在则自动创建用户和接种档案。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        <Collapse style={{ marginBottom: 24 }}>
          <Panel
            header={
              <Space>
                <DownloadOutlined />
                <span>查看导入模板说明</span>
              </Space>
            }
            key="template"
            onChange={() => !templateInfo && handleLoadTemplate()}
          >
            {templateInfo && (
              <div>
                <Title level={5}>Excel列说明</Title>
                <Table
                  dataSource={templateInfo.template_columns}
                  rowKey="name"
                  pagination={false}
                  size="small"
                >
                  <Table.Column
                    title="列名"
                    dataIndex="name"
                    key="name"
                    render={(text: string, record: any) => (
                      <Space>
                        <span style={{ fontWeight: 'bold' }}>{text}</span>
                        {record.required && <Tag color="red">必填</Tag>}
                      </Space>
                    )}
                  />
                  <Table.Column title="说明" dataIndex="description" key="description" />
                </Table>

                <Divider />

                <Title level={5}>示例数据</Title>
                <Descriptions bordered column={1} size="small">
                  {Object.entries(templateInfo.example_row || {}).map(([key, value]) => (
                    <Descriptions.Item key={key} label={key}>
                      {String(value)}
                    </Descriptions.Item>
                  ))}
                </Descriptions>

                <Divider />

                <Title level={5}>注意事项</Title>
                <ul>
                  {templateInfo.notes?.map((note: string, idx: number) => (
                    <li key={idx}>
                      <Text>{note}</Text>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Panel>
        </Collapse>

        <Dragger {...uploadProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">
            点击或拖拽Excel文件到此区域上传
          </p>
          <p className="ant-upload-hint">
            支持 .xlsx 和 .xls 格式
          </p>
        </Dragger>

        {loading && (
          <div style={{ textAlign: 'center', padding: 24 }}>
            <Space>
              <UploadOutlined spin />
              <span>正在处理数据，请稍候...</span>
            </Space>
          </div>
        )}

        {result && (
          <div style={{ marginTop: 24 }}>
            <Divider>
              <Space>
                <CheckCircleOutlined />
                <span>导入结果</span>
              </Space>
            </Divider>

            <Descriptions bordered column={3} size="small">
              <Descriptions.Item
                label="总记录数"
                contentStyle={{ fontSize: 24, fontWeight: 'bold' }}
              >
                {result.total}
              </Descriptions.Item>
              <Descriptions.Item
                label="成功"
                contentStyle={{ fontSize: 24, fontWeight: 'bold', color: '#52c41a' }}
              >
                {result.success}
              </Descriptions.Item>
              <Descriptions.Item
                label="失败"
                contentStyle={{ fontSize: 24, fontWeight: 'bold', color: '#ff4d4f' }}
              >
                {result.failed}
              </Descriptions.Item>
            </Descriptions>

            {result.errors && result.errors.length > 0 && (
              <div style={{ marginTop: 16 }}>
                <Alert
                  message={
                    <Space>
                      <WarningOutlined />
                      <span>错误详情 (显示前100条)</span>
                    </Space>
                  }
                  type="warning"
                  showIcon
                />
                <div style={{
                  marginTop: 8,
                  maxHeight: 300,
                  overflow: 'auto',
                  background: '#fff2f0',
                  padding: 12,
                  borderRadius: 4
                }}>
                  {result.errors.map((error, idx) => (
                    <div key={idx} style={{ padding: '4px 0', borderBottom: '1px solid #ffccc7' }}>
                      <CloseCircleOutlined style={{ color: '#ff4d4f', marginRight: 8 }} />
                      <Text type="danger">{error}</Text>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {result.success > 0 && (
              <Alert
                message={
                  <Space>
                    <CheckCircleOutlined />
                    <span>成功导入 {result.success} 条记录</span>
                    {result.imported_ids && result.imported_ids.length > 0 && (
                      <Tag color="green">
                        记录ID: {result.imported_ids.slice(0, 5).join(', ')}
                        {result.imported_ids.length > 5 && '...'}
                      </Tag>
                    )}
                  </Space>
                }
                type="success"
                showIcon
                style={{ marginTop: 16 }}
              />
            )}
          </div>
        )}
      </Card>
    </div>
  );
};

export default ImportPage;
