import { useCallback, useState, useRef } from 'react';
import ReactFlow, {
  Node,
  Edge,
  Controls,
  Background,
  MiniMap,
  addEdge,
  useNodesState,
  useEdgesState,
  Connection,
  ReactFlowProvider,
  BackgroundVariant,
} from 'reactflow';
import 'reactflow/dist/style.css';
import {
  Box,
  Drawer,
  Typography,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Button,
  TextField,
  Stack,
  IconButton,
  Divider,
  Paper,
} from '@mui/material';
import {
  SmartToy,
  Psychology,
  Storage,
  Code,
  Web,
  Email,
  Assessment,
  Description,
  VerifiedUser,
  Security,
  BugReport,
  CallSplit,
  Loop,
  Webhook,
  Api,
  Person,
  PlayArrow,
  Save,
  Upload,
  Download,
} from '@mui/icons-material';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { workflowApi } from '../services/api';

const NODE_TYPES = [
  { type: 'trigger', label: 'Trigger', icon: <PlayArrow />, color: '#10b981' },
  { type: 'agent', label: 'Agent Node', icon: <SmartToy />, color: '#6366f1' },
  { type: 'llm', label: 'LLM Node', icon: <Psychology />, color: '#8b5cf6' },
  { type: 'condition', label: 'Condition', icon: <CallSplit />, color: '#f59e0b' },
  { type: 'loop', label: 'Loop', icon: <Loop />, color: '#22d3ee' },
  { type: 'webhook', label: 'Webhook', icon: <Webhook />, color: '#ec4899' },
  { type: 'api', label: 'API Call', icon: <Api />, color: '#14b8a6' },
  { type: 'human_approval', label: 'Human Approval', icon: <Person />, color: '#ef4444' },
  { type: 'database', label: 'Database', icon: <Storage />, color: '#64748b' },
];

const AGENT_TYPES = [
  { type: 'planner', label: 'Planner', icon: <Psychology /> },
  { type: 'research', label: 'Research', icon: <Web /> },
  { type: 'rag', label: 'RAG', icon: <Storage /> },
  { type: 'sql', label: 'SQL', icon: <Storage /> },
  { type: 'data_analyst', label: 'Data Analyst', icon: <Assessment /> },
  { type: 'python', label: 'Python', icon: <Code /> },
  { type: 'web_search', label: 'Web Search', icon: <Web /> },
  { type: 'email', label: 'Email', icon: <Email /> },
  { type: 'report', label: 'Report', icon: <Assessment /> },
  { type: 'documentation', label: 'Documentation', icon: <Description /> },
  { type: 'qa', label: 'QA', icon: <VerifiedUser /> },
  { type: 'security', label: 'Security', icon: <Security /> },
  { type: 'code_reviewer', label: 'Code Reviewer', icon: <BugReport /> },
];

let nodeId = 0;
const getNodeId = () => `node_${++nodeId}`;

interface WorkflowBuilderProps {
  workflowId?: string;
  initialNodes?: Node[];
  initialEdges?: Edge[];
  onSave?: (definition: { nodes: Node[]; edges: Edge[] }) => void;
}

function WorkflowBuilderInner({ initialNodes = [], initialEdges = [], onSave }: WorkflowBuilderProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [workflowName, setWorkflowName] = useState('Untitled Workflow');
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const queryClient = useQueryClient();

  const saveMutation = useMutation({
    mutationFn: (data: unknown) => workflowApi.create(data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['workflows'] }),
  });

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge({ ...params, animated: true }, eds)),
    [setEdges]
  );

  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();
      const type = event.dataTransfer.getData('application/reactflow');
      const agentType = event.dataTransfer.getData('application/agenttype');
      if (!type || !reactFlowWrapper.current) return;

      const bounds = reactFlowWrapper.current.getBoundingClientRect();
      const position = {
        x: event.clientX - bounds.left - 100,
        y: event.clientY - bounds.top - 25,
      };

      const newNode: Node = {
        id: getNodeId(),
        type: 'default',
        position,
        data: {
          label: agentType ? AGENT_TYPES.find((a) => a.type === agentType)?.label || type : type,
          nodeType: type,
          agentType: agentType || undefined,
        },
        style: {
          border: '2px solid #6366f1',
          borderRadius: 8,
          padding: 10,
          background: '#12121a',
          color: '#f1f5f9',
          minWidth: 150,
        },
      };

      setNodes((nds) => nds.concat(newNode));
    },
    [setNodes]
  );

  const onDragStart = (event: React.DragEvent, nodeType: string, agentType?: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    if (agentType) event.dataTransfer.setData('application/agenttype', agentType);
    event.dataTransfer.effectAllowed = 'move';
  };

  const handleSave = () => {
    const definition = {
      nodes: nodes.map((n) => ({
        id: n.id,
        type: n.data.nodeType || 'agent',
        position: n.position,
        data: n.data,
      })),
      edges: edges.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
      })),
    };

    if (onSave) {
      onSave(definition as unknown as { nodes: Node[]; edges: Edge[] });
    } else {
      saveMutation.mutate({
        name: workflowName,
        definition,
        trigger_type: 'manual',
      });
    }
  };

  const handleExport = () => {
    const data = JSON.stringify({ name: workflowName, nodes, edges }, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${workflowName.replace(/\s+/g, '_')}.json`;
    a.click();
  };

  const handleImport = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      const data = JSON.parse(e.target?.result as string);
      if (data.name) setWorkflowName(data.name);
      if (data.nodes) setNodes(data.nodes);
      if (data.edges) setEdges(data.edges);
    };
    reader.readAsText(file);
  };

  return (
    <Box sx={{ display: 'flex', height: 'calc(100vh - 120px)' }}>
      <Drawer
        variant="permanent"
        sx={{
          width: 240,
          flexShrink: 0,
          '& .MuiDrawer-paper': { width: 240, position: 'relative', bgcolor: 'background.paper' },
        }}
      >
        <Box sx={{ p: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Node Types
          </Typography>
          <List dense>
            {NODE_TYPES.map((node) => (
              <ListItemButton
                key={node.type}
                draggable
                onDragStart={(e) => onDragStart(e, node.type)}
                sx={{ borderRadius: 1, mb: 0.5 }}
              >
                <ListItemIcon sx={{ minWidth: 36, color: node.color }}>{node.icon}</ListItemIcon>
                <ListItemText primary={node.label} primaryTypographyProps={{ variant: 'body2' }} />
              </ListItemButton>
            ))}
          </List>
          <Divider sx={{ my: 2 }} />
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            Agents
          </Typography>
          <List dense sx={{ maxHeight: 300, overflow: 'auto' }}>
            {AGENT_TYPES.map((agent) => (
              <ListItemButton
                key={agent.type}
                draggable
                onDragStart={(e) => onDragStart(e, 'agent', agent.type)}
                sx={{ borderRadius: 1, mb: 0.5 }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>{agent.icon}</ListItemIcon>
                <ListItemText primary={agent.label} primaryTypographyProps={{ variant: 'body2' }} />
              </ListItemButton>
            ))}
          </List>
        </Box>
      </Drawer>

      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <Paper sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 2, borderRadius: 0 }}>
          <TextField
            size="small"
            value={workflowName}
            onChange={(e) => setWorkflowName(e.target.value)}
            sx={{ minWidth: 250 }}
          />
          <Box sx={{ flex: 1 }} />
          <Button startIcon={<Upload />} component="label" size="small">
            Import
            <input type="file" hidden accept=".json" onChange={handleImport} />
          </Button>
          <Button startIcon={<Download />} onClick={handleExport} size="small">
            Export
          </Button>
          <Button
            variant="contained"
            startIcon={<Save />}
            onClick={handleSave}
            disabled={saveMutation.isPending}
          >
            Save Workflow
          </Button>
        </Paper>

        <Box ref={reactFlowWrapper} sx={{ flex: 1 }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onDrop={onDrop}
            onDragOver={onDragOver}
            onNodeClick={(_, node) => setSelectedNode(node)}
            fitView
          >
            <Controls />
            <MiniMap nodeColor="#6366f1" maskColor="rgba(0,0,0,0.6)" />
            <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#333" />
          </ReactFlow>
        </Box>
      </Box>

      {selectedNode && (
        <Drawer
          anchor="right"
          open={!!selectedNode}
          onClose={() => setSelectedNode(null)}
          variant="persistent"
          sx={{ '& .MuiDrawer-paper': { width: 300, position: 'relative' } }}
        >
          <Box sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>Node Properties</Typography>
            <Stack spacing={2} mt={2}>
              <TextField
                label="Label"
                size="small"
                value={selectedNode.data.label || ''}
                onChange={(e) => {
                  setNodes((nds) =>
                    nds.map((n) =>
                      n.id === selectedNode.id
                        ? { ...n, data: { ...n.data, label: e.target.value } }
                        : n
                    )
                  );
                }}
              />
              {selectedNode.data.nodeType === 'agent' && (
                <TextField
                  label="Task"
                  size="small"
                  multiline
                  rows={3}
                  value={selectedNode.data.task || ''}
                  onChange={(e) => {
                    setNodes((nds) =>
                      nds.map((n) =>
                        n.id === selectedNode.id
                          ? { ...n, data: { ...n.data, task: e.target.value } }
                          : n
                      )
                    );
                  }}
                />
              )}
              {selectedNode.data.nodeType === 'llm' && (
                <TextField
                  label="Prompt"
                  size="small"
                  multiline
                  rows={4}
                  value={selectedNode.data.prompt || ''}
                  onChange={(e) => {
                    setNodes((nds) =>
                      nds.map((n) =>
                        n.id === selectedNode.id
                          ? { ...n, data: { ...n.data, prompt: e.target.value } }
                          : n
                      )
                    );
                  }}
                />
              )}
            </Stack>
          </Box>
        </Drawer>
      )}
    </Box>
  );
}

export default function WorkflowBuilder(props: WorkflowBuilderProps) {
  return (
    <ReactFlowProvider>
      <WorkflowBuilderInner {...props} />
    </ReactFlowProvider>
  );
}
