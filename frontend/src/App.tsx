import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import {
  ThemeProvider,
  createTheme,
  CssBaseline,
  Box,
  Container,
  Grid,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  Button,
  TextField,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  IconButton,
  Chip,
  CircularProgress
} from '@mui/material';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip as RechartsTooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid
} from 'recharts';

// Flat, developer-first professional LIGHT theme (Linear/Vercel light style)
const dashboardTheme = createTheme({
  palette: {
    mode: 'light',
    background: {
      default: '#f8fafc', // Light slate-blue background
      paper: '#ffffff', // Pure white cards
    },
    primary: {
      main: '#2563eb', // Royal blue
    },
    success: {
      main: '#10b981', // Emerald
    },
    error: {
      main: '#ef4444', // Red
    },
    text: {
      primary: '#0f172a', // Dark slate text
      secondary: '#475569', // Muted slate text
    },
  },
  typography: {
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
    h4: {
      fontWeight: 600,
      letterSpacing: '-0.02em',
      color: '#0f172a',
    },
    h5: {
      fontWeight: 600,
      letterSpacing: '-0.01em',
      color: '#0f172a',
    },
    h6: {
      fontWeight: 600,
      color: '#0f172a',
    },
  },
  components: {
    MuiCard: {
      styleOverrides: {
        root: {
          background: '#ffffff',
          border: '1px solid #e2e8f0',
          borderRadius: 8,
          boxShadow: 'none',
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          textTransform: 'none',
          borderRadius: 6,
          fontWeight: 500,
          boxShadow: 'none',
          '&:hover': {
            boxShadow: 'none',
          },
        },
      },
    },
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            borderRadius: 6,
            backgroundColor: '#ffffff',
          },
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderBottom: '1px solid #e2e8f0',
          color: '#0f172a',
        },
      },
    },
  },
});

const INTENT_COLORS: { [key: string]: string } = {
  "Schedule Appointment": '#2563eb',
  "Cancel Appointment": '#ef4444',
  "Medication Refill Request": '#10b981',
  "Reschedule Appointment": '#f59e0b',
  "Modify Appointment": '#8b5cf6',
  "Front Desk Request": '#ec4899',
  "General Inquiry": '#06b6d4',
  "Emergency Request": '#dc2626',
  "Billing/Insurance Question": '#eab308',
  "No User Request": '#64748b',
  "Other Intents": '#94a3b8',
};

const DEFAULT_COLOR = '#94a3b8';

interface CallClassification {
  id: number;
  source_id: number;
  call_id: string;
  clinic_name: string;
  primary_intent: string;
  secondary_intent: string | null;
  outcome: string;
  raw_label: string;
  transcript: any;
  classified_at: string;
}

interface DashboardData {
  total_calls: number;
  clinics_count: number;
  unclassified_count: number;
  unclassified_pct: number;
  peak_month_label: string;
  peak_month_value: number;
  intent_distribution: Array<{ name: string; value: number }>;
  monthly_volume: Array<{ month: string; volume: number }>;
  min_date: string | null;
  max_date: string | null;
  is_classifying: boolean;
  total_transcripts: number;
  total_classified: number;
}

interface MonthlyIntent {
  intent_name: string;
  total: number;
}

export default function App() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [recentCalls, setRecentCalls] = useState<CallClassification[]>([]);
  const [monthlyBreakdown, setMonthlyBreakdown] = useState<MonthlyIntent[]>([]);
  const [selectedMonth, setSelectedMonth] = useState<string>('');
  const [selectedCall, setSelectedCall] = useState<CallClassification | null>(null);
  const [modalOpen, setModalOpen] = useState<boolean>(false);
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const fetchDashboard = useCallback(async (showLoading = false) => {
    if (showLoading) setLoading(true);
    try {
      const params: any = {};
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;

      const res = await axios.get('/classify/dashboard', { params });
      setDashboard(res.data);

      if (res.data.monthly_volume?.length && !selectedMonth) {
        setSelectedMonth(res.data.monthly_volume[res.data.monthly_volume.length - 1].month);
      }
    } catch (error) {
      console.error("Dashboard error", error);
    } finally {
      if (showLoading) setLoading(false);
    }
  }, [startDate, endDate, selectedMonth]);

  const fetchRecentCalls = useCallback(async () => {
    try {
      const res = await axios.get('/classify/recent?limit=10');
      setRecentCalls(res.data);
    } catch (error) {
      console.error("Recent calls error", error);
    }
  }, []);

  const fetchMonthlyBreakdown = useCallback(async (month: string) => {
    if (!month) return;
    try {
      const res = await axios.get(`/classify/monthly-intents?month=${month}`);
      setMonthlyBreakdown(res.data);
    } catch (error) {
      console.error("Monthly breakdown error", error);
    }
  }, []);

  // Fetch initial dashboard and recent calls
  useEffect(() => {
    const load = async () => {
      setLoading(true);
      await fetchDashboard(false);
      await fetchRecentCalls();
      setLoading(false);
    };
    load();
  }, [fetchDashboard, fetchRecentCalls]);

  // Fetch monthly breakdown when selected month changes
  useEffect(() => {
    if (selectedMonth) {
      fetchMonthlyBreakdown(selectedMonth);
    }
  }, [selectedMonth, fetchMonthlyBreakdown]);

  // Polling for progress updates if background classification is active
  useEffect(() => {
    let timer: any;
    if (dashboard?.is_classifying) {
      timer = setInterval(() => {
        fetchDashboard(false);
        fetchRecentCalls();
      }, 3000);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [dashboard?.is_classifying, fetchDashboard, fetchRecentCalls]);

  const refreshData = async () => {
    setRefreshing(true);
    await fetchDashboard(false);
    await fetchRecentCalls();
    if (selectedMonth) {
      await fetchMonthlyBreakdown(selectedMonth);
    }
    setRefreshing(false);
  };

  const clearClassification = async () => {
    const confirmed = window.confirm("Clear all classifications?");
    if (!confirmed) return;

    setLoading(true);
    try {
      await axios.delete("/classify/clear");
      setDashboard(null);
      setRecentCalls([]);
      setMonthlyBreakdown([]);
      setSelectedMonth("");
      await fetchDashboard(true);
    } catch (error) {
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleBarClick = (data: any) => {
    if (data?.month) {
      setSelectedMonth(data.month);
    }
  };

  const openTranscript = (call: CallClassification) => {
    setSelectedCall(call);
    setModalOpen(true);
  };

  const closeTranscript = () => {
    setModalOpen(false);
    setSelectedCall(null);
  };

  const renderTranscriptBubble = (turn: any, idx: number) => {
    const isAgent = turn.role === 'agent';
    return (
      <Box
        key={idx}
        sx={{
          display: 'flex',
          justifyContent: isAgent ? 'flex-start' : 'flex-end',
          mb: 2,
        }}
      >
        <Box
          sx={{
            maxWidth: '75%',
            borderRadius: 2,
            p: 1.5,
            backgroundColor: isAgent ? '#f1f5f9' : '#dbeafe',
            border: isAgent ? '1px solid #e2e8f0' : '1px solid #bfdbfe',
          }}
        >
          <Typography variant="caption" sx={{ fontWeight: 600, color: isAgent ? '#2563eb' : '#4f46e5', display: 'block', mb: 0.5 }}>
            {isAgent ? 'AGENT' : 'PATIENT'}
          </Typography>
          <Typography variant="body2" sx={{ color: isAgent ? '#0f172a' : '#1e3a8a', lineHeight: 1.5 }}>
            {turn.message || turn.text || ''}
          </Typography>
        </Box>
      </Box>
    );
  };

  return (
    <ThemeProvider theme={dashboardTheme}>
      <CssBaseline />
      <Box sx={{ minHeight: '100vh', py: 4, background: '#f8fafc' }}>
        <Container
          maxWidth={false}
          disableGutters
          sx={{
            px: { xs: 2, sm: 3, md: 4, lg: 5 },
            width: "100%",
          }}
        >
          {/* Header */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4, flexWrap: 'wrap', gap: 2 }}>
            <Box>
              <Typography variant="h4" gutterBottom>
                Call Intent Analytics
              </Typography>
              <Typography color="text.secondary" variant="body2">
                Monitor routing outcomes, intent distribution, and clinic activities.
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', gap: 1.5 }}>
              <Button
                variant="outlined"
                disabled={refreshing || loading}
                onClick={refreshData}
                sx={{ borderColor: '#cbd5e1', color: '#475569', backgroundColor: '#ffffff' }}
              >
                {refreshing ? 'Refreshing...' : 'Refresh'}
              </Button>
              <Button
                variant="outlined"
                color="error"
                onClick={clearClassification}
                sx={{ borderColor: 'rgba(239, 68, 68, 0.3)' }}
              >
                Reset
              </Button>
            </Box>
          </Box>

          {/* Classification Progress */}
          {dashboard?.is_classifying && (
            <Card sx={{ mb: 4 }}>
              <CardContent>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1.5 }}>
                  <Typography color="primary" variant="body2" fontWeight={600} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <CircularProgress size={14} thickness={5} />
                    Processing transcripts...
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {dashboard.total_classified} / {dashboard.total_transcripts} Classified ({Math.round((dashboard.total_classified / dashboard.total_transcripts) * 100)}%)
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={dashboard.total_transcripts ? (dashboard.total_classified / dashboard.total_transcripts) * 100 : 0}
                  sx={{ height: 6, borderRadius: 3 }}
                />
              </CardContent>
            </Card>
          )}

          {/* Filters */}
          <Card sx={{ mb: 4 }}>
            <CardContent sx={{ p: 2.5 }}>
              <Grid container spacing={2} alignItems="center">
                <Grid size={{ xs: 12, md: 4 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="Start Date"
                    type="date"
                    value={startDate}
                    onChange={e => setStartDate(e.target.value)}
                    InputLabelProps={{ shrink: true }}
                  />
                </Grid>
                <Grid size={{ xs: 12, md: 4 }}>
                  <TextField
                    fullWidth
                    size="small"
                    label="End Date"
                    type="date"
                    value={endDate}
                    onChange={e => setEndDate(e.target.value)}
                    InputLabelProps={{ shrink: true }}
                  />
                </Grid>
                <Grid size={{ xs: 12, md: 4 }}>
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Button
                      fullWidth
                      variant="contained"
                      onClick={() => fetchDashboard(true)}
                    >
                      Apply
                    </Button>
                    <Button
                      variant="outlined"
                      sx={{ borderColor: '#cbd5e1' }}
                      onClick={() => {
                        setStartDate('');
                        setEndDate('');
                        axios.get('/classify/dashboard').then(res => {
                          setDashboard(res.data);
                        });
                      }}
                    >
                      Clear
                    </Button>
                  </Box>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {loading && !dashboard ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', py: 12 }}>
              <CircularProgress size={40} sx={{ mb: 2 }} />
              <Typography color="text.secondary" variant="body2">
                Loading database stats...
              </Typography>
            </Box>
          ) : (
            <>
              {/* KPI Cards */}
              <Grid container spacing={3} sx={{ mb: 4 }}>
                {[
                  { label: "Classified Calls", value: dashboard?.total_calls || 0 },
                  { label: "Active Clinics", value: dashboard?.clinics_count || 0 },
                  { label: "Unclassified Rate", value: `${dashboard?.unclassified_pct || 0}%`, sub: `(${dashboard?.unclassified_count || 0} calls)` },
                  { label: "Peak Month", value: dashboard?.peak_month_label || "-", sub: dashboard?.peak_month_value ? `(${dashboard.peak_month_value} calls)` : '' }
                ].map((item, index) => (
                  <Grid size={{ xs: 12, sm: 6, md: 3 }} key={index}>
                    <Card sx={{ height: 110 }}>
                      <CardContent sx={{ height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center', p: 2.5 }}>
                        <Typography variant="caption" color="text.secondary" sx={{ mb: 0.5 }}>
                          {item.label}
                        </Typography>
                        <Typography variant="h5">
                          {item.value}
                        </Typography>
                        {'sub' in item && item.sub && (
                          <Typography variant="caption" color="text.secondary">
                            {item.sub}
                          </Typography>
                        )}
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>

              {/* Charts Section */}
              <Grid container spacing={3} sx={{ mb: 4 }}>
                {/* Intent Distribution */}
                <Grid size={{ xs: 12, md: 6 }}>
                  <Card sx={{ height: 400 }}>
                    <CardContent sx={{ height: '100%', display: 'flex', flexDirection: 'column', p: 3 }}>
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="h6">Intent Distribution</Typography>
                        <Typography variant="caption" color="text.secondary">Distribution of routing reasons across all clinics</Typography>
                      </Box>
                      <Box sx={{ flexGrow: 1, minHeight: 250, position: 'relative' }}>
                        {dashboard?.intent_distribution && dashboard.intent_distribution.length > 0 ? (
                          <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                              <Pie
                                data={dashboard.intent_distribution}
                                cx="50%"
                                cy="50%"
                                innerRadius={85}
                                outerRadius={135}
                                paddingAngle={2.5}
                                dataKey="value"
                              >
                                {dashboard.intent_distribution.map((entry, index) => (
                                  <Cell
                                    key={index}
                                    fill={INTENT_COLORS[entry.name] || DEFAULT_COLOR}
                                  />
                                ))}
                              </Pie>
                              <RechartsTooltip
                                contentStyle={{
                                  background: "#ffffff",
                                  border: "1px solid #e2e8f0",
                                  borderRadius: 6
                                }}
                                itemStyle={{ color: "#0f172a" }}
                              />
                            </PieChart>
                          </ResponsiveContainer>
                        ) : (
                          <Box sx={{ height: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
                            <Typography color="text.secondary" variant="body2">No distribution data available</Typography>
                          </Box>
                        )}
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>

                {/* Monthly Volume */}
                <Grid size={{ xs: 12, md: 6 }}>
                  <Card sx={{ height: 400 }}>
                    <CardContent sx={{ height: '100%', display: 'flex', flexDirection: 'column', p: 3 }}>
                      <Box sx={{ mb: 2 }}>
                        <Typography variant="h6">Monthly Call Volume</Typography>
                        <Typography variant="caption" color="text.secondary">Click on a monthly bar to view the intents trend details</Typography>
                      </Box>
                      <Box sx={{ flexGrow: 1, minHeight: 250 }}>
                        {dashboard?.monthly_volume && dashboard.monthly_volume.length > 0 ? (
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart
                              data={dashboard.monthly_volume}
                              margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                              onClick={(state) => {
                                if (state?.activePayload?.[0]) {
                                  handleBarClick(state.activePayload[0].payload);
                                }
                              }}
                            >
                              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                              <XAxis dataKey="month" stroke="#475569" fontSize={11} />
                              <YAxis stroke="#475569" fontSize={11} />
                              <RechartsTooltip
                                contentStyle={{
                                  background: "#ffffff",
                                  border: "1px solid #e2e8f0",
                                  borderRadius: 6
                                }}
                                itemStyle={{ color: "#0f172a" }}
                              />
                              <Bar
                                dataKey="volume"
                                radius={[3, 3, 0, 0]}
                                cursor="pointer"
                              >
                                {dashboard.monthly_volume.map((entry, idx) => (
                                  <Cell
                                    key={idx}
                                    fill={entry.month === selectedMonth ? '#8b5cf6' : '#3b82f6'}
                                  />
                                ))}
                              </Bar>
                            </BarChart>
                          </ResponsiveContainer>
                        ) : (
                          <Box sx={{ height: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
                            <Typography color="text.secondary" variant="body2">No historical data available</Typography>
                          </Box>
                        )}
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>

              {/* Monthly Intent Breakdown Details */}
              {selectedMonth && (
                <Card sx={{ mb: 4 }}>
                  <CardContent sx={{ p: 3.5 }}>
                    <Typography variant="h6" color="primary" gutterBottom>
                      Intents Breakdown for {selectedMonth}
                    </Typography>
                    <Grid container spacing={4} sx={{ mt: 1 }} alignItems="center">
                      <Grid size={{ xs: 12, md: 7 }}>
                        <Box sx={{ height: 250 }}>
                          {monthlyBreakdown.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                              <BarChart
                                data={monthlyBreakdown}
                                layout="vertical"
                                margin={{ left: 60, right: 20, top: 0, bottom: 0 }}
                              >
                                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                <XAxis type="number" stroke="#475569" fontSize={11} />
                                <YAxis dataKey="intent_name" type="category" stroke="#475569" fontSize={11} />
                                <RechartsTooltip
                                  contentStyle={{
                                    background: "#ffffff",
                                    border: "1px solid #e2e8f0",
                                    borderRadius: 6
                                  }}
                                  itemStyle={{ color: "#0f172a" }}
                                />
                                <Bar
                                  dataKey="total"
                                  radius={[0, 3, 3, 0]}
                                >
                                  {monthlyBreakdown.map((entry, idx) => (
                                    <Cell
                                      key={idx}
                                      fill={INTENT_COLORS[entry.intent_name] || DEFAULT_COLOR}
                                    />
                                  ))}
                                </Bar>
                              </BarChart>
                            </ResponsiveContainer>
                          ) : (
                            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                              <Typography color="text.secondary" variant="body2">No data for selected month.</Typography>
                            </Box>
                          )}
                        </Box>
                      </Grid>
                      <Grid size={{ xs: 12, md: 5 }}>
                        <Typography variant="caption" color="text.secondary" sx={{ letterSpacing: '0.05em', fontWeight: 600 }} display="block" gutterBottom>
                          DISTRIBUTION DETAIL
                        </Typography>
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, mt: 2 }}>
                          {monthlyBreakdown.map((item, idx) => {
                            const color = INTENT_COLORS[item.intent_name] || DEFAULT_COLOR;
                            return (
                              <Box key={idx} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                                  <Box sx={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: color }} />
                                  <Typography variant="body2" sx={{ fontWeight: 500 }}>
                                    {item.intent_name}
                                  </Typography>
                                </Box>
                                <Chip
                                  label={`${item.total} calls`}
                                  size="small"
                                  sx={{
                                    backgroundColor: '#f1f5f9',
                                    color: '#0f172a',
                                    fontWeight: 600,
                                    borderRadius: '4px',
                                    border: '1px solid #e2e8f0'
                                  }}
                                />
                              </Box>
                            );
                          })}
                        </Box>
                      </Grid>
                    </Grid>
                  </CardContent>
                </Card>
              )}

              {/* Recent Classified Calls Table */}
              <Card sx={{ mb: 4 }}>
                <CardContent sx={{ p: 3.5 }}>
                  <Typography variant="h6" gutterBottom>
                    Recent Classified Calls
                  </Typography>
                  <TableContainer component={Paper} sx={{ backgroundColor: 'transparent', backgroundImage: 'none', border: 'none', boxShadow: 'none', mt: 2 }}>
                    <Table size="medium">
                      <TableHead sx={{ backgroundColor: '#f1f5f9' }}>
                        <TableRow>
                          <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Source ID</TableCell>
                          <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Clinic Name</TableCell>
                          <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Primary Intent</TableCell>
                          <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Outcome</TableCell>
                          <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Raw Label</TableCell>
                          <TableCell align="right" sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 600, color: '#475569' }}>Action</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {recentCalls.length > 0 ? (
                          recentCalls.map((call) => (
                            <TableRow key={call.id} hover sx={{ '&:hover': { backgroundColor: '#f8fafc !important' } }}>
                              <TableCell sx={{ borderBottom: '1px solid #e2e8f0' }}>#{call.source_id}</TableCell>
                              <TableCell sx={{ borderBottom: '1px solid #e2e8f0' }}>
                                <Chip label={call.clinic_name || 'Unknown'} size="small" variant="outlined" sx={{ color: '#1e3a8a', borderColor: '#bfdbfe', backgroundColor: '#eff6ff', borderRadius: '4px' }} />
                              </TableCell>
                              <TableCell sx={{ borderBottom: '1px solid #e2e8f0', fontWeight: 500 }}>
                                {call.primary_intent}
                              </TableCell>
                              <TableCell sx={{ borderBottom: '1px solid #e2e8f0' }}>
                                <Chip
                                  label={call.outcome}
                                  size="small"
                                  sx={{
                                    backgroundColor: call.outcome === 'Success' ? '#d1fae5' : '#fee2e2',
                                    color: call.outcome === 'Success' ? '#065f46' : '#991b1b',
                                    fontWeight: 600,
                                    borderRadius: '4px',
                                    border: call.outcome === 'Success' ? '1px solid #a7f3d0' : '1px solid #fca5a5'
                                  }}
                                />
                              </TableCell>
                              <TableCell sx={{ borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: '0.8rem' }}>
                                {call.raw_label}
                              </TableCell>
                              <TableCell align="right" sx={{ borderBottom: '1px solid #e2e8f0' }}>
                                <Button
                                  variant="outlined"
                                  size="small"
                                  onClick={() => openTranscript(call)}
                                  sx={{ borderColor: '#cbd5e1', color: '#475569' }}
                                >
                                  View
                                </Button>
                              </TableCell>
                            </TableRow>
                          ))
                        ) : (
                          <TableRow>
                            <TableCell colSpan={6} align="center" sx={{ borderBottom: 'none', py: 4 }}>
                              <Typography color="text.secondary" variant="body2">No classifications processed yet.</Typography>
                            </TableCell>
                          </TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </TableContainer>
                </CardContent>
              </Card>
            </>
          )}
        </Container>
      </Box>

      {/* Transcript Dialog */}
      <Dialog
        open={modalOpen}
        onClose={closeTranscript}
        maxWidth="md"
        fullWidth
        PaperProps={{
          sx: {
            backgroundColor: '#ffffff',
            backgroundImage: 'none',
            borderRadius: 2,
            border: '1px solid #e2e8f0',
          }
        }}
      >
        <DialogTitle sx={{ m: 0, p: 2.5, display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #e2e8f0' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Typography variant="h6">
              Transcript: Call #{selectedCall?.source_id}
            </Typography>
            <Chip
              label={selectedCall?.clinic_name || 'No Clinic'}
              size="small"
              variant="outlined"
              sx={{ color: '#1e3a8a', borderColor: '#bfdbfe', backgroundColor: '#eff6ff', borderRadius: '4px' }}
            />
          </Box>
          <IconButton onClick={closeTranscript} sx={{ color: '#475569', fontSize: '1rem', padding: 1 }} aria-label="close">
            ✕
          </IconButton>
        </DialogTitle>
        <DialogContent sx={{ p: 3, backgroundColor: '#f8fafc', maxHeight: '55vh', overflowY: 'auto' }}>
          <Box sx={{ mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
            <Paper sx={{ p: 2, flexGrow: 1, border: '1px solid #e2e8f0', backgroundColor: '#ffffff', borderRadius: 1 }}>
              <Typography variant="caption" color="text.secondary" display="block">PRIMARY INTENT</Typography>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mt: 0.5 }}>{selectedCall?.primary_intent}</Typography>
            </Paper>
            <Paper sx={{ p: 2, flexGrow: 1, border: '1px solid #e2e8f0', backgroundColor: '#ffffff', borderRadius: 1 }}>
              <Typography variant="caption" color="text.secondary" display="block">SECONDARY INTENT</Typography>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mt: 0.5 }}>{selectedCall?.secondary_intent || 'None'}</Typography>
            </Paper>
            <Paper sx={{ p: 2, flexGrow: 1, border: '1px solid #e2e8f0', backgroundColor: '#ffffff', borderRadius: 1 }}>
              <Typography variant="caption" color="text.secondary" display="block">CALL OUTCOME</Typography>
              <Typography variant="subtitle2" sx={{ fontWeight: 600, mt: 0.5, color: selectedCall?.outcome === 'Success' ? '#10b981' : '#ef4444' }}>{selectedCall?.outcome}</Typography>
            </Paper>
          </Box>

          <Box sx={{ mt: 2 }}>
            {selectedCall?.transcript && Array.isArray(selectedCall.transcript) ? (
              selectedCall.transcript.map((turn, idx) => renderTranscriptBubble(turn, idx))
            ) : (
              <Typography color="text.secondary" align="center" variant="body2">Transcript content is empty or unavailable.</Typography>
            )}
          </Box>
        </DialogContent>
        <DialogActions sx={{ p: 2, borderTop: '1px solid #e2e8f0', gap: 1 }}>
          <Button variant="contained" onClick={closeTranscript} sx={{ px: 4 }}>
            Close
          </Button>
        </DialogActions>
      </Dialog>
    </ThemeProvider>
  );
}