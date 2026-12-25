export type ToolInfo = { name: string; description: string; source: string };

export type MCPStatus = {
  configured: boolean;
  connected: boolean;
  status: string;
  servers: string[];
  tools: ToolInfo[];
  error: string;
};

export type ToolLog = {
  id: number;
  event: string;
  tool_name: string;
  status: string;
  detail: string;
  created_at: string;
};

export type ResearchRecord = {
  id: number;
  thread_id: string;
  query: string;
  answer: string;
  citations: string[];
  tool_logs: { event?: string; tool_name?: string; status?: string; detail?: string }[];
  created_at: string;
};

export type Job = {
  title: string;
  company: string;
  location: string;
  employment_type: string;
  description: string;
  apply_link: string;
  source: string;
};

export type JobSearchResponse = {
  source: string;
  results: Job[];
  error: string;
  skill: string;
  location: string;
};

export type JobSearchHistoryItem = {
  id: number;
  skill: string;
  location: string;
  employment_type: string;
  experience_level: string;
  source: string;
  result_count: number;
  created_at: string;
};

export type SavedJob = {
  id: number;
  title: string;
  company: string;
  location: string;
  employment_type: string;
  description: string;
  apply_link: string;
  source: string;
  saved_at: string;
};

export type DashboardData = {
  research_count: number;
  job_search_count: number;
  saved_jobs: number;
  recent_research: ResearchRecord[];
  recent_searches: {
    id: number;
    skill: string;
    location: string;
    source: string;
    result_count: number;
    created_at: string;
  }[];
  trending_skills: { skill: string; count: number }[];
  mcp: MCPStatus;
};
