
const BASE_URL = "https://roadguard-backend-11xd.onrender.com";

// ========================================
// COMMON API REQUEST FUNCTION
// ========================================

export async function apiRequest(endpoint, options = {}) {
  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
      ...options.headers,
    },
  });

  const contentType = response.headers.get("content-type");

  const data = contentType?.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message =
      typeof data === "object"
        ? data.detail || data.message || "Something went wrong."
        : data || "Something went wrong.";

    throw new Error(message);
  }

  return data;
}

// ========================================
// INCIDENT APIs
// ========================================

// Create incident
export function createIncident(incidentData) {
  return apiRequest("/api/incidents/", {
    method: "POST",
    body: JSON.stringify(incidentData),
  });
}

// Get all incidents
export function getIncidents() {
  return apiRequest("/api/incidents/");
}

// Get one incident
export function getIncident(incidentId) {
  return apiRequest(`/api/incidents/${incidentId}`);
}

// ========================================
// MEDIA UPLOAD APIs
// ========================================

// Upload image or video
export function uploadMedia(incidentId, file) {
  const formData = new FormData();

  formData.append("file", file);

  return apiRequest(`/api/media/upload/${incidentId}`, {
    method: "POST",
    body: formData,
  });
}

// Get uploaded media belonging to an incident
export function getIncidentMedia(incidentId) {
  return apiRequest(`/api/media/incident/${incidentId}`);
}

// Get public URL for an uploaded file
export function getMediaUrl(filePath) {
  if (!filePath) return "";

  const normalizedPath = filePath.replace(/\\/g, "/");

  const filename = normalizedPath.split("/").pop();

  return `${BASE_URL}/uploads/${encodeURIComponent(filename)}`;
}

// ========================================
// YOLO DETECTION APIs
// ========================================

// Run YOLO detection
export function runDetection(mediaId, confidence = 0.05) {
  return apiRequest(
    `/api/detection/run/${mediaId}?confidence=${confidence}`,
    {
      method: "POST",
    }
  );
}

// Get detections belonging to an incident
export function getDetections(incidentId) {
  return apiRequest(`/api/detection/incident/${incidentId}`);
}

// ========================================
// AI ANALYSIS APIs
// ========================================

// Generate AI incident analysis using Groq
export function analyzeIncident(incidentId) {
  return apiRequest(`/api/ai/analyze-incident/${incidentId}`, {
    method: "POST",
  });
}

// Generate AI complaint draft
export function generateComplaint(incidentId) {
  return apiRequest(`/api/ai/generate-complaint/${incidentId}`, {
    method: "POST",
  });
}

// ========================================
// GOVERNMENT COMPLAINT APIs
// ========================================

// Save complaint draft
export function createComplaint(complaintData) {
  return apiRequest("/api/complaints/", {
    method: "POST",
    body: JSON.stringify(complaintData),
  });
}

// Get all saved complaints
export function getComplaints() {
  return apiRequest("/api/complaints/");
}

// Get complaint details and status history
export function getComplaint(complaintId) {
  return apiRequest(`/api/complaints/${complaintId}`);
}

// Record actual government complaint submission
export function submitComplaint(complaintId, submissionData) {
  return apiRequest(`/api/complaints/${complaintId}/submit`, {
    method: "POST",
    body: JSON.stringify(submissionData),
  });
}

// Update complaint status
export function updateComplaintStatus(complaintId, statusData) {
  return apiRequest(`/api/complaints/${complaintId}/status`, {
    method: "PATCH",
    body: JSON.stringify(statusData),
  });
}

// ========================================
// SOCIAL MEDIA APIs
// ========================================

// Generate and save social media draft
export function generateSocialPost(incidentId) {
  return apiRequest(`/api/social-media/generate/${incidentId}`, {
    method: "POST",
  });
}

// Get social media post history for an incident
export function getSocialPosts(incidentId) {
  return apiRequest(`/api/social-media/incident/${incidentId}`);
}

// Update existing social media draft
export function updateSocialPost(postId, postContent) {
  return apiRequest(`/api/social-media/${postId}`, {
    method: "PUT",
    body: JSON.stringify({
      post_content: postContent,
    }),
  });
}
// Get overdue complaints
export function getOverdueComplaints() {
  return apiRequest("/api/complaints/overdue");
}

// Generate escalation notice
export function escalateComplaint(complaintId) {
  return apiRequest(
    `/api/complaints/${complaintId}/escalate`,
    {
      method: "POST",
    }
  );
}


// ========================================
// BEFORE AND AFTER REPAIR VERIFICATION
// ========================================

export function getVerifications(incidentId) {
  return apiRequest(`/api/verification/incident/${incidentId}`);
}

export function uploadAfterRepair(
  incidentId,
  beforeMediaId,
  file,
  remarks = ""
) {
  const formData = new FormData();

  formData.append("before_media_id", beforeMediaId);
  formData.append("file", file);
  formData.append("remarks", remarks);

  return apiRequest(
    `/api/verification/${incidentId}/upload-after`,
    {
      method: "POST",
      body: formData,
    }
  );
}

export function submitCitizenVerificationResponse(
  verificationId,
  fixed,
  remarks = ""
) {
  return apiRequest(
    `/api/verification/${verificationId}/citizen-response`,
    {
      method: "POST",
      body: JSON.stringify({
        fixed,
        remarks,
      }),
    }
  );
}

export function reviewVerification(
  verificationId,
  approved,
  remarks = ""
) {
  return apiRequest(
    `/api/verification/${verificationId}/admin-review`,
    {
      method: "POST",
      body: JSON.stringify({
        approved,
        remarks,
      }),
    }
  );
}


// NOTIFICATION API FUNCTIONS

export function getNotifications(userId) {
  return apiRequest(`/api/notifications/?user_id=${userId}`);
}

export function getUnreadNotificationCount(userId) {
  return apiRequest(
    `/api/notifications/unread-count?user_id=${userId}`
  );
}

export function markNotificationRead(notificationId, userId) {
  return apiRequest(
    `/api/notifications/${notificationId}/read?user_id=${userId}`,
    { method: "PATCH" }
  );
}

export function markAllNotificationsRead(userId) {
  return apiRequest(
    `/api/notifications/read-all?user_id=${userId}`,
    { method: "PATCH" }
  );
}

export function deleteNotification(notificationId, userId) {
  return apiRequest(
    `/api/notifications/${notificationId}?user_id=${userId}`,
    { method: "DELETE" }
  );
}