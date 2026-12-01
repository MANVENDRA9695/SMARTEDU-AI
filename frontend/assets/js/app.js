let currentUser = null;
let studentId = null;

async function api(path, options = {}) {
  const headers = {"Content-Type":"application/json", ...(options.headers || {})};
  const token = localStorage.getItem("smartedu_token");
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(path, {...options, headers});
  if (!response.ok) {
    let message = "Request failed";
    try { message = (await response.json()).detail || message; } catch {}
    throw new Error(message);
  }
  if (response.status === 204) return null;
  return response.json();
}

function toast(message) {
  const node = document.getElementById("toast");
  node.textContent = message;
  node.classList.add("show");
  setTimeout(() => node.classList.remove("show"), 2600);
}

document.getElementById("login-form").addEventListener("submit", async event => {
  event.preventDefault();
  try {
    const result = await api("/api/auth/login", {method:"POST", body:JSON.stringify({
      email:document.getElementById("email").value,
      password:document.getElementById("password").value
    })});
    localStorage.setItem("smartedu_token", result.access_token);
    currentUser = result.user;
    await showApp();
  } catch (error) {
    document.getElementById("login-error").textContent = error.message;
  }
});

async function showApp() {
  document.getElementById("login-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");
  const me = await api("/api/auth/me");
  currentUser = me;
  studentId = me.profile_id;
  document.getElementById("user-label").textContent = `${me.name} · ${me.role}`;
  document.querySelectorAll(".admin-only").forEach(element => element.classList.toggle("hidden", me.role !== "admin"));
  document.querySelectorAll(".teacher-only").forEach(element => element.classList.toggle("hidden", me.role === "student"));
  await loadDashboard();
}

document.getElementById("logout").addEventListener("click", async () => {
  try { await api("/api/auth/logout", {method:"POST"}); } catch {}
  localStorage.removeItem("smartedu_token");
  location.reload();
});

document.querySelectorAll(".nav").forEach(button => button.addEventListener("click", async () => {
  document.querySelectorAll(".nav").forEach(item => item.classList.remove("active"));
  button.classList.add("active");
  document.querySelectorAll(".section").forEach(section => section.classList.add("hidden"));
  const name = button.dataset.section;
  document.getElementById(`${name}-section`).classList.remove("hidden");
  document.getElementById("page-title").textContent = name.replace(/^\w/, letter => letter.toUpperCase());
  if (name === "dashboard") await loadDashboard();
  if (name === "profile") await loadProfile();
  if (name === "attendance") await loadAttendance();
  if (name === "academic") await loadAcademic();
  if (name === "coding") await loadCoding();
  if (name === "insights") await loadInsights();
  if (name === "exams") await loadExams();
  if (name === "syllabus") await loadSyllabus();
  if (name === "whatif") await loadWhatIf();
  if (name === "coach") await loadCoach();
  if (name === "reports") await loadReports();
  if (name === "users") await loadUsers();
  if (name === "subjects") await loadSubjects();
}));

async function loadDashboard() {
  if (currentUser.role === "student") {
    const data = await api(`/api/dashboards/student/${studentId}`);
    document.getElementById("dashboard-content").innerHTML = `
      <div class="stats">
        <article class="stat-card"><span>Attendance</span><strong>${data.attendance_percentage}%</strong></article>
        <article class="stat-card"><span>Academic Average</span><strong>${data.academic_percentage}%</strong></article>
        <article class="stat-card"><span>Coding Problems</span><strong>${data.coding_problems_solved}</strong></article>
        <article class="stat-card"><span>Overall Score</span><strong>${data.overall_score}</strong></article>
      </div>
      <div class="grid">
        <article class="panel"><div class="panel-head"><h2>Profile Overview</h2></div><div class="panel-body"><strong>${data.profile.name}</strong><p>${data.profile.enrollment_number} · ${data.profile.course}</p><p>Semester ${data.profile.semester} · Section ${data.profile.section}</p></div></article>
        <article class="panel"><div class="panel-head"><h2>Performance Insights</h2></div><div class="panel-body">${renderTags(data.strengths,"good")}${renderTags(data.improvement_areas,"warning")}<p>${data.suggestions.join("<br>") || "No suggestions available."}</p></div></article>
      </div>`;
  } else if (currentUser.role === "teacher") {
    const data = await api("/api/dashboards/teacher");
    document.getElementById("dashboard-content").innerHTML = dashboardCards([["Students",data.students],["Subjects",data.subjects],["Class Sessions",data.class_sessions]]);
  } else {
    const data = await api("/api/dashboards/admin");
    document.getElementById("dashboard-content").innerHTML = dashboardCards([["Users",data.users],["Students",data.students],["Teachers",data.teachers],["Subjects",data.subjects],["Assessments",data.assessments]]);
  }
}

function dashboardCards(items) {
  return `<div class="stats">${items.map(([label,value]) => `<article class="stat-card"><span>${label}</span><strong>${value}</strong></article>`).join("")}</div>`;
}
function renderTags(items, className) {
  return items.map(item => `<span class="tag ${className}">${item}</span> `).join("");
}

async function loadProfile() {
  if (currentUser.role !== "student") {
    document.getElementById("profile-section").innerHTML = `<article class="panel"><div class="panel-head"><h2>Authorized Student Profiles</h2></div><div id="profile-list"></div></article>`;
    const students = await api("/api/students");
    document.getElementById("profile-list").innerHTML = students.map(s => `<div class="list-row"><span><strong>${s.name}</strong></span><span>${s.enrollment_number}</span><span>${s.course} · Sem ${s.semester}</span></div>`).join("") || '<div class="panel-body">No student profiles available.</div>';
  } else {
    const data = await api(`/api/students/${studentId}`);
    document.getElementById("profile-section").innerHTML = `<article class="panel"><div class="panel-head"><h2>My Student Profile</h2></div><div class="panel-body"><p><strong>Name:</strong> ${data.name}</p><p><strong>Email:</strong> ${data.email}</p><p><strong>Enrollment:</strong> ${data.enrollment_number}</p><p><strong>Course:</strong> ${data.course}</p><p><strong>Semester:</strong> ${data.semester}</p><p><strong>Section:</strong> ${data.section}</p></div></article>`;
  }
}

async function loadAttendance() {
  if (currentUser.role !== "student") {
    const [students, sessions] = await Promise.all([
      api("/api/students"),
      api("/api/attendance/sessions")
    ]);
    document.getElementById("attendance-content").innerHTML =
      `<div class="panel-body"><strong>Authorized students</strong></div>` +
      students.map(student => `<div class="list-row"><span>${student.name}</span><span>${student.enrollment_number}</span><span>Student ID: ${student.id}</span></div>`).join("") +
      `<div class="panel-body"><strong>Assigned class sessions</strong></div>` +
      sessions.map(session => `<div class="list-row"><span>Session ID: ${session.id}</span><span>Subject ID: ${session.subject_id}</span><span>${session.session_date}</span></div>`).join("");
    return;
  }
  if (!studentId) { document.getElementById("attendance-content").innerHTML = '<div class="panel-body">Student profile is required. Register and seed demo student data first.</div>'; return; }
  const data = await api(`/api/attendance/${studentId}`);
  document.getElementById("attendance-content").innerHTML = `<div class="panel-body"><strong>${data.percentage}% attendance</strong> ${data.warning ? '<span class="tag warning">Below threshold</span>' : '<span class="tag good">On track</span>'}</div><div>${data.history.map(row => `<div class="list-row"><span>${row.subject}</span><span>${row.date}</span><span class="tag ${row.status === "present" ? "good" : "warning"}">${row.status}</span></div>`).join("") || '<div class="panel-body">No attendance records.</div>'}</div>`;
}

async function loadAcademic() {
  if (currentUser.role !== "student") {
    const [students, assessments] = await Promise.all([api("/api/students"), api("/api/assessments")]);
    document.getElementById("academic-content").innerHTML =
      `<div class="panel-body"><strong>Authorized students</strong></div>` +
      students.map(student => `<div class="list-row"><span>${student.name}</span><span>${student.enrollment_number}</span><span>Student ID: ${student.id}</span></div>`).join("") +
      `<div class="panel-body"><strong>Assessments</strong></div>` +
      assessments.map(item => `<div class="list-row"><span>Assessment ID: ${item.id}</span><span>${item.title}</span><span>Max: ${item.maximum_marks}</span></div>`).join("");
    return;
  }
  if (!studentId) { document.getElementById("academic-content").innerHTML = '<div class="panel-body">Student profile is required.</div>'; return; }
  const data = await api(`/api/academic/${studentId}`);
  document.getElementById("academic-content").innerHTML = `<div class="panel-body"><strong>Average: ${data.average_percentage}%</strong></div>${data.history.map(row => `<div class="list-row"><span>${row.subject}</span><span>${row.title}: ${row.obtained_marks}/${row.maximum_marks}</span><span class="tag">${row.grade}</span></div>`).join("") || '<div class="panel-body">No academic marks.</div>'}`;
}

async function loadCoding() {
  if (!studentId) { document.getElementById("coding-content").innerHTML = '<div class="panel-body">Student profile is required.</div>'; return; }
  const data = await api(`/api/coding/${studentId}`);
  document.getElementById("coding-content").innerHTML = `<div class="panel-body"><strong>${data.total_problems_solved} problems solved</strong> · ${data.total_submissions} submissions</div>${data.history.map(row => `<div class="list-row"><span>${row.platform}</span><span>${row.problems_solved} solved</span><span>${row.source} · ${row.date}</span></div>`).join("") || '<div class="panel-body">No coding activity.</div>'}`;
}

async function loadInsights() {
  if (!studentId) { document.getElementById("insights-content").innerHTML = '<div class="panel-body">Student profile is required.</div>'; return; }
  const data = await api(`/api/insights/${studentId}`, {method:"POST"});
  document.getElementById("insights-content").innerHTML = `<div class="panel-body"><strong>Overall score: ${data.overall_score}</strong><p>${data.method}</p><h3>Strengths</h3>${renderTags(data.strengths,"good") || "No strengths identified."}<h3>Improvement Areas</h3>${renderTags(data.improvement_areas,"warning") || "No improvement areas identified."}<h3>Suggestions</h3><ul>${data.suggestions.map(item => `<li>${item}</li>`).join("") || "<li>No suggestions available.</li>"}</ul></div>`;
}

async function loadExams() {
  const exams = await api("/api/exams");
  document.getElementById("exams-content").innerHTML = exams.map(exam =>
    `<div class="list-row"><span><strong>${exam.title}</strong></span><span>${exam.exam_date}</span><span>Maximum: ${exam.maximum_marks}</span></div>`
  ).join("") || '<div class="panel-body">No exams scheduled.</div>';
}

async function loadSyllabus() {
  const topics = await api("/api/syllabus/topics");
  let weak = {status:"insufficient_data", weak_topics:[], message:"Topic-level data unavailable."};
  if (studentId) {
    try { weak = await api(`/api/analysis/weak-topics/${studentId}`); } catch {}
  }
  document.getElementById("syllabus-content").innerHTML =
    `<div class="panel-body"><strong>Syllabus Topics</strong></div>` +
    topics.map(topic => `<div class="list-row"><span>${topic.title}</span><span>${topic.subtopic || "No subtopic"}</span><span class="tag">${topic.difficulty}</span></div>`).join("") +
    `<div class="panel-body"><strong>Weak-Topic Status</strong><p>${weak.message}</p></div>` +
    weak.weak_topics.map(topic => `<div class="list-row"><span>${topic.topic}</span><span>${topic.subtopic}</span><span>${topic.assessment_percentage}%</span></div>`).join("");
}

async function loadWhatIf() {
  document.getElementById("whatif-content").innerHTML =
    '<div class="panel-body">Enter hypothetical values and run the simulation. Results are labelled as simulated.</div>';
}

async function loadCoach() {
  document.getElementById("coach-content").innerHTML =
    '<p>Ask a question about risk, attendance, subjects, or study focus. The fallback coach uses authorized database values.</p>';
}

async function loadReports() {
  if (!studentId) { document.getElementById("reports-content").innerHTML = '<div class="panel-body">Student profile is required.</div>'; return; }
  document.getElementById("reports-content").innerHTML = `<div class="panel-body"><p>Download the current report using actual stored values.</p><button class="data-button" id="csv-download">Download Performance CSV</button></div>`;
  document.getElementById("csv-download").addEventListener("click", async () => {
    const response = await fetch(`/api/reports/performance/${studentId}/csv`, {headers:{Authorization:"Bearer "+localStorage.getItem("smartedu_token")}});
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a"); link.href=url; link.download=`smartedu_${studentId}_report.csv`; link.click(); URL.revokeObjectURL(url);
  });
}

async function loadUsers() {
  const users = await api("/api/admin/users");
  document.getElementById("users-content").innerHTML = users.map(user =>
    `<div class="list-row"><span><strong>${user.name}</strong> · ${user.role}</span><span>${user.email}</span><span>${user.is_active ? '<span class="tag good">Active</span>' : '<span class="tag warning">Inactive</span>'}</span></div>`
  ).join("") || '<div class="panel-body">No users available.</div>';
}

async function loadSubjects() {
  const subjects = await api("/api/subjects");
  document.getElementById("subjects-content").innerHTML = subjects.map(subject => `<div class="list-row"><span>${subject.name}</span><span>${subject.code}</span><span>Semester ${subject.semester}</span></div>`).join("") || '<div class="panel-body">No subjects available.</div>';
}

document.getElementById("subject-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.semester = Number(payload.semester);
  try { await api("/api/subjects", {method:"POST", body:JSON.stringify(payload)}); toast("Subject created"); event.target.reset(); await loadSubjects(); } catch (error) { toast(error.message); }
});

document.getElementById("admin-user-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  try {
    await api("/api/admin/users", {method:"POST", body:JSON.stringify(payload)});
    toast("User created");
    event.target.reset();
    await loadUsers();
  } catch (error) {
    toast(error.message);
  }
});

document.getElementById("assessment-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.subject_id = Number(payload.subject_id);
  payload.maximum_marks = Number(payload.maximum_marks);
  try {
    await api("/api/assessments", {method:"POST", body:JSON.stringify(payload)});
    toast("Assessment created");
    event.target.reset();
    await loadAcademic();
  } catch (error) {
    toast(error.message);
  }
});

document.getElementById("marks-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.student_id = Number(payload.student_id);
  payload.assessment_id = Number(payload.assessment_id);
  payload.obtained_marks = Number(payload.obtained_marks);
  try {
    await api("/api/academic/marks", {method:"POST", body:JSON.stringify(payload)});
    toast("Marks saved");
    event.target.reset();
  } catch (error) {
    toast(error.message);
  }
});
document.getElementById("coding-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.student_id=Number(payload.student_id); payload.problems_solved=Number(payload.problems_solved); payload.submissions=Number(payload.submissions);
  try { await api("/api/coding/activity",{method:"POST",body:JSON.stringify(payload)}); toast("Coding activity added"); await loadCoding(); } catch (error) { toast(error.message); }
});
document.getElementById("attendance-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.student_id=Number(payload.student_id); payload.session_id=Number(payload.session_id);
  try { await api("/api/attendance",{method:"POST",body:JSON.stringify(payload)}); toast("Attendance saved"); } catch (error) { toast(error.message); }
});

document.getElementById("attendance-projection-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (!studentId) { toast("Student profile is required"); return; }
  const raw = Object.fromEntries(new FormData(event.target).entries());
  const payload = {
    student_id: studentId,
    subject_id: Number(raw.subject_id),
    upcoming_lectures: Number(raw.upcoming_lectures),
    required_percent: Number(raw.required_percent)
  };
  try {
    const result = await api("/api/attendance/project", {method:"POST", body:JSON.stringify(payload)});
    document.getElementById("attendance-content").insertAdjacentHTML("beforeend",
      `<div class="panel-body"><span class="tag warning">Attendance Projection</span>
      <p>${result.explanation}</p><p>Current: ${result.current_percent}% · If attend all: ${result.projected_if_attend_all}% · If attend none: ${result.projected_if_attend_none}%</p></div>`);
  } catch (error) { toast(error.message); }
});

document.getElementById("exam-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.subject_id = Number(payload.subject_id);
  payload.maximum_marks = Number(payload.maximum_marks);
  try {
    await api("/api/exams", {method:"POST", body:JSON.stringify(payload)});
    toast("Exam created");
    event.target.reset();
    await loadExams();
  } catch (error) { toast(error.message); }
});

document.getElementById("syllabus-unit-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.subject_id = Number(payload.subject_id);
  payload.sequence_number = Number(payload.sequence_number);
  try {
    await api("/api/syllabus/units", {method:"POST", body:JSON.stringify(payload)});
    toast("Syllabus unit created");
  } catch (error) { toast(error.message); }
});

document.getElementById("syllabus-topic-form").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.unit_id = Number(payload.unit_id);
  try {
    await api("/api/syllabus/topics", {method:"POST", body:JSON.stringify(payload)});
    toast("Syllabus topic created");
    await loadSyllabus();
  } catch (error) { toast(error.message); }
});

document.getElementById("whatif-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (!studentId) { toast("Student profile is required"); return; }
  const raw = Object.fromEntries(new FormData(event.target).entries());
  const payload = {
    student_id: studentId,
    next_assessment_score: raw.next_assessment_score === "" ? null : Number(raw.next_assessment_score),
    remaining_attendance_percent: raw.remaining_attendance_percent === "" ? null : Number(raw.remaining_attendance_percent),
    weak_topic_study_hours: raw.weak_topic_study_hours === "" ? null : Number(raw.weak_topic_study_hours)
  };
  try {
    const result = await api("/api/analysis/what-if", {method:"POST", body:JSON.stringify(payload)});
    document.getElementById("whatif-content").innerHTML =
      `<div class="panel-body"><span class="tag warning">SIMULATED</span>
      <p>Simulated academic percentage: <strong>${result.simulated_academic_percentage}%</strong></p>
      <p>Simulated attendance percentage: <strong>${result.simulated_attendance_percentage}%</strong></p>
      <p>Simulated overall score: <strong>${result.simulated_overall_score}</strong></p>
      <p>${result.assumptions.join("<br>")}</p></div>`;
  } catch (error) { toast(error.message); }
});

document.getElementById("coach-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (!studentId) { toast("Student profile is required"); return; }
  const payload = Object.fromEntries(new FormData(event.target).entries());
  payload.student_id = studentId;
  try {
    const result = await api("/api/assistant/coach", {method:"POST", body:JSON.stringify(payload)});
    document.getElementById("coach-content").innerHTML =
      `<span class="tag">${result.mode}</span><p>${result.answer}</p><small>${result.disclaimer}</small>`;
  } catch (error) { toast(error.message); }
});

if (localStorage.getItem("smartedu_token")) showApp().catch(() => {
  localStorage.removeItem("smartedu_token");
  document.getElementById("login-view").classList.remove("hidden");
  document.getElementById("app-view").classList.add("hidden");
});
