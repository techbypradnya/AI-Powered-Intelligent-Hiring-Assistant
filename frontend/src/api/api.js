import axios from "axios";

const client = axios.create({ baseURL: "/api" });

export const api = {
  health: () => client.get("/health").then((r) => r.data),

  createJob: (payload) => client.post("/jobs", payload).then((r) => r.data),
  listJobs: () => client.get("/jobs").then((r) => r.data),

  uploadResumes: (files) => {
    const form = new FormData();
    [...files].forEach((f) => form.append("files", f));
    return client
      .post("/resumes/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },
  listResumes: () => client.get("/resumes").then((r) => r.data),
  getResume: (id) => client.get(`/resumes/${id}`).then((r) => r.data),

  runMatch: (jobId, resumeIds) =>
    client
      .post("/match", { job_description_id: jobId, resume_ids: resumeIds || null })
      .then((r) => r.data),
  getMatches: (jobId) => client.get(`/jobs/${jobId}/matches`).then((r) => r.data),

  updateMatch: (matchId, data) => client.patch(`/matches/${matchId}`, data).then((r) => r.data),

  getJobAnalytics: (jobId) => client.get(`/jobs/${jobId}/analytics`).then((r) => r.data),
  exportJobCSV: (jobId) =>
    client
      .get(`/jobs/${jobId}/export/csv`, { responseType: "blob" })
      .then((r) => r.data),

  getCandidates: (params = {}, config = {}) =>
    client.get(`/candidates`, { params, ...config }).then((r) => r.data),
  getCandidateStageSummary: (jobId) =>
    client.get(`/candidates/stage-summary`, { params: jobId ? { job_id: jobId } : {} }).then((r) => r.data),
  exportCandidatesCSV: (params = {}) =>
    client.get(`/candidates/export/csv`, { params, responseType: "blob" }).then((r) => r.data),

  downloadResumeReport: (resumeId) =>
    client.get(`/resumes/${resumeId}/report/pdf`, { responseType: "blob" }).then((r) => r.data),
  startAIInterview: (payload) =>
    client.post("/interviews/ai-screen/start", payload).then((r) => r.data),
  answerAIInterview: (sessionId, payload) =>
    client.post(`/interviews/ai-screen/${sessionId}/answer`, payload).then((r) => r.data),
  getAIInterview: (sessionId) =>
    client.get(`/interviews/ai-screen/${sessionId}`).then((r) => r.data),
  listResumeInterviews: (resumeId) =>
    client.get(`/interviews/resume/${resumeId}`).then((r) => r.data),

  createScorecard: (payload) =>
    client.post(`/interviews/scorecard`, payload).then((r) => r.data),
  listScorecards: (resumeId, jobId) =>
    client.get(`/interviews/resume/${resumeId}/scorecards`, { params: jobId ? { job_id: jobId } : {} }).then((r) => r.data),

  chat: (resumeId, message, history) =>
    client.post("/chat", { resume_id: resumeId, message, history }).then((r) => r.data),
};
