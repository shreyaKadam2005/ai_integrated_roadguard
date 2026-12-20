
import { useEffect, useState } from "react";
import "./App.css";

import Analytics from "./components/Analytics";
import SocialMedia from "./pages/SocialMedia";
import NotificationBell from "./components/NotificationBell";

import {
  createIncident,
  getIncidents,
  uploadMedia,
  runDetection,
  getDetections,
  analyzeIncident,
  generateComplaint,
  createComplaint,
  getComplaints,
  getComplaint,
  submitComplaint,
  updateComplaintStatus,
  getOverdueComplaints,
  escalateComplaint,
} from "./services/api";


function EmptyState({ text }) {
  return <div className="empty-state">{text}</div>;
}


function App() {
  // Navigation
  const [activeTab, setActiveTab] = useState("overview");

  // Dashboard
  const [incidents, setIncidents] = useState([]);

  // Incident creation
  const [createdIncident, setCreatedIncident] = useState(null);
  const [hazardType, setHazardType] = useState("Pothole");
  const [description, setDescription] = useState("");

  // Location
  const [address, setAddress] = useState("");
  const [city, setCity] = useState("");
  const [stateName, setStateName] = useState("");
  const [pincode, setPincode] = useState("");

  // Media
  const [selectedFile, setSelectedFile] = useState(null);

  // Detection
  const [detections, setDetections] = useState([]);

  // AI
  const [analysis, setAnalysis] = useState("");
  const [complaint, setComplaint] = useState("");
  const [selectedIncidentId, setSelectedIncidentId] = useState("");

  // Complaint tracking
  const [complaints, setComplaints] = useState([]);
  const [overdueComplaints, setOverdueComplaints] = useState([]);
  const [escalationNotice, setEscalationNotice] = useState("");
  const [savedComplaintId, setSavedComplaintId] = useState(null);
  const [selectedTrackingId, setSelectedTrackingId] = useState("");

  const [complaintReference, setComplaintReference] = useState("");
  const [complaintRemarks, setComplaintRemarks] = useState("");

  const [newComplaintStatus, setNewComplaintStatus] =
    useState("Acknowledged");

  const [complaintHistory, setComplaintHistory] = useState([]);

  const [authorityName, setAuthorityName] =
    useState("Municipal Council");

  const [department, setDepartment] =
    useState("Road Maintenance Department");

  // Application messages
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");


  // -----------------------------------
  // LOAD INCIDENTS
  // -----------------------------------

  async function loadIncidents() {
    try {
      const data = await getIncidents();
      setIncidents(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message);
    }
  }


  // -----------------------------------
  // LOAD DETECTION RESULTS
  // -----------------------------------

  async function loadDetections(incidentId) {
    if (!incidentId) return;

    try {
      const data = await getDetections(incidentId);

      setDetections(
        Array.isArray(data)
          ? data
          : data.detections || data.results || []
      );
    } catch (err) {
      setError(err.message);
    }
  }


  // -----------------------------------
  // LOAD COMPLAINTS
  // -----------------------------------

  async function loadComplaints() {
    try {
      const data = await getComplaints();

      setComplaints(
        Array.isArray(data.complaints)
          ? data.complaints
          : []
      );
    } catch (err) {
      setError(err.message);
    }
  }


  // -----------------------------------
  // LOAD OVERDUE COMPLAINTS
  // -----------------------------------

  async function loadOverdueComplaints() {
    try {
      const data = await getOverdueComplaints();

      setOverdueComplaints(
        Array.isArray(data.complaints)
          ? data.complaints
          : []
      );
    } catch (err) {
      setError(err.message);
    }
  }


  // -----------------------------------
  // INITIAL LOADING
  // -----------------------------------

  useEffect(() => {
    loadIncidents();
    loadComplaints();
    loadOverdueComplaints();
  }, []);

  useEffect(() => {
    if (activeTab === "complaints" || activeTab === "overview") {
      loadComplaints();
      loadOverdueComplaints();
    }
  }, [activeTab]);


  // -----------------------------------
  // CLEAR MESSAGES
  // -----------------------------------

  function clearMessages() {
    setError("");
    setMessage("");
  }


  // -----------------------------------
  // SELECT INCIDENT
  // -----------------------------------

  function selectIncident(id) {
    setSelectedIncidentId(String(id));
    setCreatedIncident(null);
    setAnalysis("");
    setComplaint("");
    setDetections([]);
  }


  // -----------------------------------
  // CREATE INCIDENT
  // -----------------------------------

  async function handleCreateIncident() {
    clearMessages();

    if (
      ![address, city, stateName, pincode].some(
        (value) => value.trim()
      )
    ) {
      setError(
        "Please enter at least an address, city, state, or pincode."
      );
      return;
    }

    setLoading(true);

    try {
      const incidentData = {
        hazard_type: hazardType,
        description: description || null,
        severity: "Medium",
        location: {
          address: address || null,
          city: city || null,
          state: stateName || null,
          pincode: pincode.trim() || null,
        },
      };

      const result = await createIncident(incidentData);

      setCreatedIncident(result);
      setSelectedIncidentId(String(result.id));

      setDetections([]);
      setAnalysis("");
      setComplaint("");
      setSelectedFile(null);

      await loadIncidents();

      setMessage(
        `Incident created successfully! Your Incident ID is ${result.id}.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // UPLOAD MEDIA AND RUN YOLO
  // -----------------------------------

  async function handleUploadAndDetect() {
    clearMessages();

    if (!createdIncident) {
      setError("Please create an incident first.");
      return;
    }

    if (!selectedFile) {
      setError("Please select an image or video.");
      return;
    }

    setLoading(true);

    try {
      const incidentId = createdIncident.id;

      setMessage("Uploading media...");

      const uploadResult = await uploadMedia(
        incidentId,
        selectedFile
      );

      const mediaId =
        uploadResult.id ||
        uploadResult.media_id ||
        uploadResult.media?.id;

      if (!mediaId) {
        throw new Error(
          "Upload succeeded but media ID was not returned."
        );
      }

      setMessage("Running YOLO road damage detection...");

      const detectionResult = await runDetection(
        mediaId,
        0.05
      );

      await loadDetections(incidentId);
      await loadIncidents();

      setMessage(
        `YOLO detection completed. ${
          detectionResult.total_detections ?? 0
        } detections found.`
      );

      setSelectedFile(null);

      const fileInput = document.getElementById("mediaInput");

      if (fileInput) {
        fileInput.value = "";
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // AI INCIDENT ANALYSIS
  // -----------------------------------

  async function handleAnalyzeIncident() {
    clearMessages();

    if (!selectedIncidentId) {
      setError("Please select an incident first.");
      return;
    }

    setLoading(true);

    try {
      const result = await analyzeIncident(
        selectedIncidentId
      );

      setAnalysis(
        result.ai_analysis ||
        result.response ||
        result.analysis ||
        result.message ||
        JSON.stringify(result, null, 2)
      );

      setMessage(
        "AI incident analysis generated successfully."
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // GENERATE AI COMPLAINT
  // -----------------------------------

  async function handleGenerateComplaint() {
    clearMessages();

    if (!selectedIncidentId) {
      setError("Please select an incident first.");
      return;
    }

    setLoading(true);

    try {
      const result = await generateComplaint(
        selectedIncidentId
      );

      setComplaint(
        result.complaint_text ||
        result.response ||
        result.complaint ||
        result.message ||
        JSON.stringify(result, null, 2)
      );

      setSavedComplaintId(null);

      setMessage(
        "Complaint draft generated successfully."
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // SAVE COMPLAINT DRAFT
  // -----------------------------------

  async function handleSaveComplaint() {
    clearMessages();

    if (!selectedIncidentId) {
      setError("Please select an incident.");
      return;
    }

    if (!complaint.trim()) {
      setError("Generate a complaint draft first.");
      return;
    }

    setLoading(true);

    try {
      const result = await createComplaint({
        incident_id: Number(selectedIncidentId),
        authority_name: authorityName,
        department: department,
        complaint_text: complaint,
        official_portal_url: null,
      });

      setSavedComplaintId(result.complaint_id);

      setMessage(
        `Complaint saved successfully. Complaint ID: ${result.complaint_id}`
      );

      await loadComplaints();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // RECORD ACTUAL COMPLAINT SUBMISSION
  // -----------------------------------

  async function handleSubmitComplaint() {
    clearMessages();

    if (!selectedTrackingId) {
      setError("Please select a complaint.");
      return;
    }

    if (!complaintReference.trim()) {
      setError("Enter the official complaint reference number.");
      return;
    }

    setLoading(true);

    try {
      await submitComplaint(
        Number(selectedTrackingId),
        {
          complaint_reference: complaintReference.trim(),
          submission_method: "manual",
          remarks:
            complaintRemarks ||
            "Citizen confirmed actual submission.",
        }
      );

      setMessage(
        "Complaint submission details recorded successfully."
      );

      setComplaintReference("");
      setComplaintRemarks("");

      await loadComplaints();
      await loadOverdueComplaints();
      await loadComplaintHistory(selectedTrackingId);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // LOAD COMPLAINT HISTORY
  // -----------------------------------

  async function loadComplaintHistory(complaintId) {
    if (!complaintId) return;

    try {
      const data = await getComplaint(complaintId);

      setComplaintHistory(data.history || []);
    } catch (err) {
      setError(err.message);
    }
  }


  // -----------------------------------
  // GENERATE ESCALATION NOTICE
  // -----------------------------------

  async function handleEscalation(complaintId) {
    clearMessages();
    setLoading(true);

    try {
      const result = await escalateComplaint(Number(complaintId));

      setSelectedTrackingId(String(complaintId));
      setEscalationNotice(
        result.escalation_notice ||
        result.notice ||
        result.message ||
        "Escalation notice generated."
      );

      setMessage("Escalation notice generated successfully.");

      await loadComplaints();
      await loadOverdueComplaints();
      await loadComplaintHistory(complaintId);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // UPDATE COMPLAINT STATUS
  // -----------------------------------

  async function handleUpdateComplaintStatus() {
    clearMessages();

    if (!selectedTrackingId) {
      setError("Please select a complaint.");
      return;
    }

    setLoading(true);

    try {
      await updateComplaintStatus(
        Number(selectedTrackingId),
        {
          new_status: newComplaintStatus,
          remarks: complaintRemarks || null,
        }
      );

      setMessage(
        "Complaint status updated successfully."
      );

      await loadComplaints();
      await loadOverdueComplaints();
      await loadComplaintHistory(selectedTrackingId);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }


  // -----------------------------------
  // DASHBOARD STATISTICS
  // -----------------------------------

  const totalIncidents = incidents.length;

  const pendingIncidents = incidents.filter(
    (item) =>
      !["resolved", "rejected"].includes(
        String(item.status || "").toLowerCase()
      )
  ).length;

  const resolvedIncidents = incidents.filter(
    (item) =>
      String(item.status || "").toLowerCase() === "resolved" ||
      item.is_resolved === true
  ).length;

  const highIncidents = incidents.filter(
    (item) =>
      ["high", "critical"].includes(
        String(item.severity || "").toLowerCase()
      )
  ).length;


  // -----------------------------------
  // NAVIGATION
  // -----------------------------------

  function NavigationButton({ id, icon, label }) {
    return (
      <button
        className={`nav-item ${
          activeTab === id ? "active" : ""
        }`}
        onClick={() => {
          setActiveTab(id);
          clearMessages();
        }}
      >
        <span>{icon}</span>
        {label}
      </button>
    );
  }


  // -----------------------------------
  // RENDER
  // -----------------------------------

  return (
    <div className="app-layout">

      {/* SIDEBAR */}

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">RG</div>

          <div>
            <h2>RoadGuard AI</h2>
            <span>Smart Road Safety</span>
          </div>
        </div>

        <p className="nav-heading">WORKSPACE</p>

        <NavigationButton
          id="overview"
          icon="▦"
          label="Dashboard"
        />

        <NavigationButton
          id="detection"
          icon="⌕"
          label="Road Detection"
        />

        <NavigationButton
          id="ai"
          icon="✧"
          label="AI Analysis"
        />

        <NavigationButton
          id="complaints"
          icon="▤"
          label="Complaints"
        />

        {/* NEW SOCIAL MEDIA NAVIGATION */}

        <NavigationButton
          id="social"
          icon="𝕏"
          label="Social Media"
        />

        <div className="sidebar-bottom">

          <div className="system-status">
            <span className="status-dot"></span>
            Backend connection

            <small>API: 127.0.0.1:8000</small>
          </div>

          <p>RoadGuard AI © 2026</p>

        </div>

      </aside>


      {/* MAIN CONTENT */}

      <main className="main-content">

        <header className="topbar">

          <div>
            <span className="breadcrumb">
              Workspace /
            </span>

            <strong>
              {activeTab === "overview" && "Dashboard"}
              {activeTab === "detection" && "Road Detection"}
              {activeTab === "ai" && "AI Analysis"}
              {activeTab === "complaints" && "Complaints"}
              {activeTab === "social" && "Social Media"}
            </strong>
          </div>

          <button
            className="refresh-btn"
            onClick={() => {
              loadIncidents();

              if (activeTab === "complaints" || activeTab === "overview") {
                loadComplaints();
                loadOverdueComplaints();
              }
            }}
          >
            ↻ Refresh
          </button>

        </header>


        <div className="page-content">

          {/* PAGE HEADING */}

          <div className="welcome-row">

            <div>
              <p className="eyebrow">
                ROAD SAFETY INTELLIGENCE PLATFORM
              </p>

              <h1>
                {activeTab === "overview" &&
                  "Road Safety Dashboard"}

                {activeTab === "detection" &&
                  "Detect Road Damage"}

                {activeTab === "ai" &&
                  "AI Incident Analysis"}

                {activeTab === "complaints" &&
                  "Government Complaints"}

                {activeTab === "social" &&
                  "Social Media Awareness"}
              </h1>

              <p className="subtitle">
                Monitor road hazards, analyze incidents and support faster action.
              </p>
            </div>

            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: "12px",
              }}
            >
              <NotificationBell userId={1} />

              <span className="date-chip">
                ● System Workspace
              </span>
            </div>

          </div>


          {/* ERROR MESSAGE */}

          {error && (
            <div className="alert error-alert">

              <span>
                <strong>Error:</strong> {error}
              </span>

              <button onClick={() => setError("")}>
                ×
              </button>

            </div>
          )}


          {/* SUCCESS MESSAGE */}

          {message && (
            <div className="alert success-alert">

              <span>{message}</span>

              <button onClick={() => setMessage("")}>
                ×
              </button>

            </div>
          )}


          {/* DASHBOARD */}

          {activeTab === "overview" && (
            <>

              <div className="stats-grid">

                <div className="stat-card">
                  <div className="stat-icon blue">▦</div>

                  <div>
                    <p>Total Incidents</p>
                    <h2>{totalIncidents}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon orange">◷</div>

                  <div>
                    <p>Pending Incidents</p>
                    <h2>{pendingIncidents}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon green">✓</div>

                  <div>
                    <p>Resolved Incidents</p>
                    <h2>{resolvedIncidents}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon red">!</div>

                  <div>
                    <p>High / Critical</p>
                    <h2>{highIncidents}</h2>
                  </div>
                </div>

              </div>


              <div className="content-grid">

                {/* RECENT INCIDENTS */}

                <section className="panel">

                  <div className="panel-heading">

                    <div>
                      <h3>Recent Incidents</h3>
                      <p>Incidents retrieved from your backend</p>
                    </div>

                    <button
                      className="text-btn"
                      onClick={loadIncidents}
                    >
                      View latest ↻
                    </button>

                  </div>


                  {incidents.length === 0 ? (
                    <EmptyState text="No incidents found. Create your first road hazard report." />
                  ) : (

                    <div className="table-wrapper">

                      <table>

                        <thead>
                          <tr>
                            <th>Incident</th>
                            <th>Hazard</th>
                            <th>Severity</th>
                            <th>Status</th>
                            <th>Action</th>
                          </tr>
                        </thead>

                        <tbody>

                          {incidents.slice(0, 10).map((item) => (

                            <tr key={item.id}>

                              <td>
                                <strong>{item.incident_code}</strong>
                                <small>ID: {item.id}</small>
                              </td>

                              <td>{item.hazard_type}</td>

                              <td>
                                <span
                                  className={`severity ${String(
                                    item.severity || ""
                                  ).toLowerCase()}`}
                                >
                                  {item.severity}
                                </span>
                              </td>

                              <td>{item.status}</td>

                              <td>
                                <button
                                  className="small-btn"
                                  onClick={() => {
                                    selectIncident(item.id);
                                    setActiveTab("ai");
                                  }}
                                >
                                  Open
                                </button>
                              </td>

                            </tr>

                          ))}

                        </tbody>

                      </table>

                    </div>

                  )}

                </section>


                {/* QUICK ACTIONS */}

                <section className="panel quick-panel">

                  <h3>Quick Actions</h3>

                  <p>Start working on a road incident.</p>

                  <button
                    className="quick-action"
                    onClick={() => setActiveTab("detection")}
                  >
                    <span className="quick-icon blue-bg">⌕</span>

                    <span>
                      <strong>Detect Road Damage</strong>
                      <small>Report an incident and upload media</small>
                    </span>

                    <b>→</b>
                  </button>


                  <button
                    className="quick-action"
                    onClick={() => setActiveTab("ai")}
                  >
                    <span className="quick-icon purple-bg">✧</span>

                    <span>
                      <strong>AI Incident Analysis</strong>
                      <small>Understand detected damage</small>
                    </span>

                    <b>→</b>
                  </button>


                  <button
                    className="quick-action"
                    onClick={() => setActiveTab("complaints")}
                  >
                    <span className="quick-icon orange-bg">▤</span>

                    <span>
                      <strong>Generate Complaint</strong>
                      <small>Prepare an official draft</small>
                    </span>

                    <b>→</b>
                  </button>


                  {/* NEW SOCIAL MEDIA QUICK ACTION */}

                  <button
                    className="quick-action"
                    onClick={() => setActiveTab("social")}
                  >
                    <span className="quick-icon blue-bg">𝕏</span>

                    <span>
                      <strong>Social Media Awareness</strong>
                      <small>Create road safety awareness posts</small>
                    </span>

                    <b>→</b>
                  </button>

                </section>

              </div>

              <Analytics
                incidents={incidents}
                complaints={complaints}
                overdueComplaints={overdueComplaints}
              />

            </>
          )}


          {/* ROAD DETECTION */}

          {activeTab === "detection" && (

            <div className="panel workspace-panel">

              <div className="panel-heading">

                <div>
                  <h3>Report a New Road Hazard</h3>
                  <p>
                    Create an incident first. Its ID will be generated automatically.
                  </p>
                </div>

                <span className="tag">Automatic ID</span>

              </div>


              <div className="form-group">

                <label>Hazard Type</label>

                <select
                  value={hazardType}
                  onChange={(e) => {
                    setHazardType(e.target.value);
                    setCreatedIncident(null);
                  }}
                >
                  <option value="Pothole">Pothole</option>
                  <option value="Longitudinal Crack">Longitudinal Crack</option>
                  <option value="Transverse Crack">Transverse Crack</option>
                  <option value="Alligator Crack">Alligator Crack</option>
                  <option value="Waterlogging">Waterlogging</option>
                  <option value="Broken Streetlight">Broken Streetlight</option>
                  <option value="Fallen Tree">Fallen Tree</option>
                  <option value="Road Obstruction">Road Obstruction</option>
                  <option value="Damaged Road">Other Road Damage</option>
                  <option value="Other">Other Hazard</option>
                </select>

              </div>


              <div className="form-group">

                <label>Description</label>

                <textarea
                  rows="3"
                  value={description}
                  onChange={(e) => {
                    setDescription(e.target.value);
                    setCreatedIncident(null);
                  }}
                  placeholder="Describe the road hazard..."
                />

              </div>


              <div className="section-divider"></div>

              <h3 className="location-heading">
                Incident Location
              </h3>


              <div className="form-group">

                <label>Address</label>

                <input
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Road name or nearby landmark"
                />

              </div>


              <div className="location-fields">

                <div className="form-group">
                  <label>City</label>

                  <input
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    placeholder="City"
                  />
                </div>

                <div className="form-group">
                  <label>State</label>

                  <input
                    value={stateName}
                    onChange={(e) => setStateName(e.target.value)}
                    placeholder="State"
                  />
                </div>

                <div className="form-group">
                  <label>Pincode</label>

                  <input
                    value={pincode}
                    onChange={(e) => setPincode(e.target.value)}
                    placeholder="Pincode"
                  />
                </div>

              </div>


              <button
                className="primary-btn create-incident-btn"
                onClick={handleCreateIncident}
                disabled={loading || !!createdIncident}
              >
                {loading
                  ? "Creating..."
                  : createdIncident
                    ? "Incident Created ✓"
                    : "Create New Incident"}
              </button>


              {createdIncident && (

                <div className="created-incident-box">

                  <h4>Incident Created Successfully!</h4>

                  <p>
                    Incident ID: <strong>{createdIncident.id}</strong>
                  </p>

                  <p>
                    Incident Code: <strong>{createdIncident.incident_code}</strong>
                  </p>

                  <p>
                    Hazard: <strong>{createdIncident.hazard_type}</strong>
                  </p>

                </div>

              )}


              <div className="section-divider"></div>


              <div className="panel-heading">

                <div>
                  <h3>Upload Road Media</h3>
                  <p>Upload an image or video for YOLO analysis.</p>
                </div>

                <span className="tag">YOLO Detection</span>

              </div>


              <label className="upload-area" htmlFor="mediaInput">

                <div className="upload-icon">↑</div>

                <h3>Select an image or video</h3>

                <p>Choose a road image or video for analysis.</p>

                <span className="choose-file">Choose File</span>

                <input
                  id="mediaInput"
                  type="file"
                  accept="image/*,video/*"
                  onChange={(e) =>
                    setSelectedFile(e.target.files?.[0] || null)
                  }
                />

                {selectedFile && (
                  <div className="selected-file">
                    Selected: {selectedFile.name}
                  </div>
                )}

              </label>


              <button
                className="primary-btn"
                onClick={handleUploadAndDetect}
                disabled={loading || !createdIncident}
              >
                {loading
                  ? "Processing..."
                  : "Upload & Run Detection →"}
              </button>


              {!createdIncident && (
                <p className="helper-text">
                  Create an incident above before uploading media.
                </p>
              )}


              <div className="section-divider"></div>


              <div className="panel-heading">

                <div>
                  <h3>Detection Results</h3>
                  <p>Actual YOLO detection results</p>
                </div>

                <button
                  className="text-btn"
                  onClick={() => {
                    if (createdIncident) {
                      loadDetections(createdIncident.id);
                    }
                  }}
                >
                  Load results ↻
                </button>

              </div>


              {detections.length === 0 ? (

                <EmptyState text="No detection results available yet." />

              ) : (

                <div className="detection-list">

                  {detections.map((item, index) => (

                    <div
                      className="detection-item"
                      key={item.id || index}
                    >

                      <div>
                        <strong>{item.detected_class}</strong>

                        <small>
                          Model: {item.model_name || "YOLO"}
                        </small>
                      </div>

                      <div className="detection-meta">

                        <span>
                          {(
                            Number(item.confidence_score) * 100
                          ).toFixed(1)}% confidence
                        </span>

                        <span className="severity medium">
                          {item.severity || "Not assigned"}
                        </span>

                      </div>

                    </div>

                  ))}

                </div>

              )}

            </div>

          )}


          {/* AI ANALYSIS */}

          {activeTab === "ai" && (

            <div className="panel workspace-panel">

              <div className="panel-heading">

                <div>
                  <h3>AI Road Incident Analysis</h3>
                  <p>
                    Use Groq AI to understand recorded road damage.
                  </p>
                </div>

                <span className="tag purple-tag">Groq AI</span>

              </div>


              <div className="form-group">

                <label>Select Incident</label>

                <select
                  value={selectedIncidentId}
                  onChange={(e) => {
                    selectIncident(e.target.value);
                  }}
                >
                  <option value="">Choose an incident</option>

                  {incidents.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.incident_code} - {item.hazard_type}
                    </option>
                  ))}

                </select>

              </div>


              <button
                className="primary-btn"
                onClick={handleAnalyzeIncident}
                disabled={loading || !selectedIncidentId}
              >
                {loading
                  ? "Analyzing..."
                  : "Generate AI Analysis"}
              </button>


              {analysis && (

                <div className="output-box">

                  <h3>AI Analysis Result</h3>

                  <pre>{analysis}</pre>

                  <p className="notice">
                    AI-generated suggestions require human review.
                  </p>

                </div>

              )}

            </div>

          )}


          {/* COMPLAINT MANAGEMENT */}

          {activeTab === "complaints" && (

            <div className="workspace-panel">

              {/* OVERDUE COMPLAINTS AND ESCALATION */}

              <section className="panel">

                <div className="panel-heading">

                  <div>
                    <h3>Overdue Complaints</h3>
                    <p>
                      Complaints that have passed their response deadline.
                    </p>
                  </div>

                  <span className="tag">
                    {overdueComplaints.length} Overdue
                  </span>

                </div>

                {overdueComplaints.length === 0 ? (

                  <EmptyState text="No overdue complaints found." />

                ) : (

                  <div className="table-wrapper">

                    <table>

                      <thead>
                        <tr>
                          <th>Complaint ID</th>
                          <th>Authority</th>
                          <th>Status</th>
                          <th>Overdue Days</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>

                        {overdueComplaints.map((item) => (

                          <tr key={item.id}>

                            <td>#{item.id}</td>

                            <td>
                              {item.authority_name || "Not assigned"}
                            </td>

                            <td>
                              <span className="tag">
                                {item.status}
                              </span>
                            </td>

                            <td>
                              <span className="severity high">
                                {item.overdue_days ?? 0} days
                              </span>
                            </td>

                            <td>
                              <button
                                className="small-btn"
                                disabled={loading}
                                onClick={() => handleEscalation(item.id)}
                              >
                                {loading
                                  ? "Generating..."
                                  : "Generate Escalation"}
                              </button>
                            </td>

                          </tr>

                        ))}

                      </tbody>

                    </table>

                  </div>

                )}

              </section>


              {/* ESCALATION NOTICE PREVIEW */}

              {escalationNotice && (

                <section className="panel">

                  <div className="panel-heading">

                    <div>
                      <h3>Escalation Notice</h3>
                      <p>
                        Review this notice before sending it to the concerned authority.
                      </p>
                    </div>

                  </div>

                  <div className="output-box">
                    <pre>{escalationNotice}</pre>
                  </div>

                  <button
                    className="secondary-btn"
                    onClick={() => {
                      navigator.clipboard.writeText(escalationNotice);
                      setMessage("Escalation notice copied successfully.");
                    }}
                  >
                    Copy Escalation Notice
                  </button>

                </section>

              )}


              {/* GENERATE COMPLAINT */}

              <section className="panel">

                <div className="panel-heading">

                  <div>
                    <h3>Government Complaint Generator</h3>
                    <p>
                      Generate and save an official complaint draft.
                    </p>
                  </div>

                  <span className="tag">AI Complaint Draft</span>

                </div>


                <div className="form-group">

                  <label>Select Incident</label>

                  <select
                    value={selectedIncidentId}
                    onChange={(e) => {
                      selectIncident(e.target.value);
                      setSavedComplaintId(null);
                    }}
                  >
                    <option value="">Choose an incident</option>

                    {incidents.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.incident_code} - {item.hazard_type}
                      </option>
                    ))}

                  </select>

                </div>


                <div className="form-group">

                  <label>Responsible Authority</label>

                  <input
                    value={authorityName}
                    onChange={(e) =>
                      setAuthorityName(e.target.value)
                    }
                    placeholder="Municipal Council"
                  />

                </div>


                <div className="form-group">

                  <label>Department</label>

                  <input
                    value={department}
                    onChange={(e) =>
                      setDepartment(e.target.value)
                    }
                    placeholder="Road Maintenance Department"
                  />

                </div>


                <button
                  className="primary-btn"
                  onClick={handleGenerateComplaint}
                  disabled={loading || !selectedIncidentId}
                >
                  {loading
                    ? "Generating..."
                    : "Generate Complaint Draft"}
                </button>


                {complaint && (

                  <div className="output-box">

                    <h3>Complaint Draft</h3>

                    <pre>{complaint}</pre>

                    <p className="notice">
                      This complaint is a draft. It has not been submitted.
                    </p>

                    <button
                      className="secondary-btn"
                      onClick={() => {
                        navigator.clipboard.writeText(complaint);
                        setMessage("Complaint copied successfully.");
                      }}
                    >
                      Copy Complaint
                    </button>


                    <button
                      className="primary-btn"
                      onClick={handleSaveComplaint}
                      disabled={loading || !!savedComplaintId}
                    >
                      {savedComplaintId
                        ? `Saved ✓ (ID: ${savedComplaintId})`
                        : "Save Complaint to Database"}
                    </button>

                  </div>

                )}

              </section>


              {/* SAVED COMPLAINTS */}

              <section className="panel">

                <div className="panel-heading">

                  <div>
                    <h3>Saved Government Complaints</h3>
                    <p>
                      View and manage your complaint records.
                    </p>
                  </div>

                  <button
                    className="text-btn"
                    onClick={() => {
                      loadComplaints();
                      loadOverdueComplaints();
                    }}
                  >
                    Refresh ↻
                  </button>

                </div>


                <div className="stats-grid">

                  <div className="stat-card">
                    <div>
                      <p>Total Complaints</p>
                      <h2>{complaints.length}</h2>
                    </div>
                  </div>

                  <div className="stat-card">
                    <div>
                      <p>Submitted</p>
                      <h2>
                        {complaints.filter(
                          (c) => c.status === "Submitted"
                        ).length}
                      </h2>
                    </div>
                  </div>

                  <div className="stat-card">
                    <div>
                      <p>In Progress</p>
                      <h2>
                        {complaints.filter(
                          (c) => c.status === "In Progress"
                        ).length}
                      </h2>
                    </div>
                  </div>

                  <div className="stat-card">
                    <div>
                      <p>Resolved</p>
                      <h2>
                        {complaints.filter(
                          (c) => c.status === "Resolved"
                        ).length}
                      </h2>
                    </div>
                  </div>

                </div>


                {complaints.length === 0 ? (

                  <EmptyState text="No saved complaints found. Generate and save your first complaint." />

                ) : (

                  <div className="table-wrapper">

                    <table>

                      <thead>
                        <tr>
                          <th>Complaint ID</th>
                          <th>Incident ID</th>
                          <th>Authority</th>
                          <th>Reference</th>
                          <th>Status</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>

                        {complaints.map((item) => (

                          <tr key={item.id}>

                            <td>{item.id}</td>

                            <td>{item.incident_id}</td>

                            <td>
                              {item.authority_name || "Not assigned"}
                            </td>

                            <td>
                              {item.complaint_reference || "Not submitted"}
                            </td>

                            <td>
                              <span className="tag">
                                {item.status}
                              </span>
                            </td>

                            <td>
                              <button
                                className="small-btn"
                                onClick={() => {
                                  setSelectedTrackingId(
                                    String(item.id)
                                  );

                                  setComplaintRemarks("");
                                  setComplaintReference("");
                                  setComplaintHistory([]);
                                  setEscalationNotice("");

                                  setNewComplaintStatus(
                                    item.status === "Complaint Drafted"
                                      ? "Acknowledged"
                                      : "In Progress"
                                  );

                                  loadComplaintHistory(item.id);
                                }}
                              >
                                Manage
                              </button>
                            </td>

                          </tr>

                        ))}

                      </tbody>

                    </table>

                  </div>

                )}

              </section>


              {/* COMPLAINT MANAGEMENT */}

              {selectedTrackingId && (

                <section className="panel">

                  <div className="panel-heading">

                    <div>
                      <h3>
                        Manage Complaint #{selectedTrackingId}
                      </h3>

                      <p>
                        Record submission and update complaint progress.
                      </p>
                    </div>

                  </div>


                  {complaints.find(
                    (c) =>
                      c.id === Number(selectedTrackingId)
                  )?.status === "Complaint Drafted" && (

                    <>

                      <h4>Record Government Submission</h4>

                      <p className="helper-text">
                        Submit the complaint through the appropriate
                        official channel first. Then enter its actual
                        reference number here.
                      </p>


                      <div className="form-group">

                        <label>
                          Official Complaint Reference Number
                        </label>

                        <input
                          value={complaintReference}
                          onChange={(e) =>
                            setComplaintReference(e.target.value)
                          }
                          placeholder="Enter actual reference number"
                        />

                      </div>


                      <div className="form-group">

                        <label>Submission Remarks</label>

                        <textarea
                          rows="2"
                          value={complaintRemarks}
                          onChange={(e) =>
                            setComplaintRemarks(e.target.value)
                          }
                          placeholder="Optional submission remarks"
                        />

                      </div>


                      <button
                        className="primary-btn"
                        onClick={handleSubmitComplaint}
                        disabled={loading}
                      >
                        {loading
                          ? "Saving..."
                          : "Record Actual Submission"}
                      </button>

                    </>

                  )}


                  <div className="section-divider"></div>


                  <h4>Update Complaint Status</h4>


                  <div className="form-group">

                    <label>New Status</label>

                    <select
                      value={newComplaintStatus}
                      onChange={(e) =>
                        setNewComplaintStatus(e.target.value)
                      }
                    >
                      <option value="Acknowledged">
                        Acknowledged
                      </option>

                      <option value="In Progress">
                        In Progress
                      </option>

                      <option value="Resolved">
                        Resolved
                      </option>

                      <option value="Rejected">
                        Rejected
                      </option>

                    </select>

                  </div>


                  <div className="form-group">

                    <label>Status Remarks</label>

                    <textarea
                      rows="2"
                      value={complaintRemarks}
                      onChange={(e) =>
                        setComplaintRemarks(e.target.value)
                      }
                      placeholder="Enter status update remarks..."
                    />

                  </div>


                  <button
                    className="primary-btn"
                    onClick={handleUpdateComplaintStatus}
                    disabled={loading}
                  >
                    {loading
                      ? "Updating..."
                      : "Update Status"}
                  </button>


                  <div className="section-divider"></div>


                  <h4>Complaint History</h4>


                  {complaintHistory.length === 0 ? (

                    <EmptyState text="No complaint history available yet." />

                  ) : (

                    <div className="detection-list">

                      {complaintHistory.map((item) => (

                        <div
                          className="detection-item"
                          key={item.id}
                        >

                          <div>

                            <strong>
                              {item.old_status} → {item.new_status}
                            </strong>

                            <small>
                              {item.remarks || "No remarks"}
                            </small>

                            <small>
                              {item.created_at
                                ? new Date(
                                    item.created_at
                                  ).toLocaleString()
                                : ""}
                            </small>

                          </div>

                        </div>

                      ))}

                    </div>

                  )}

                </section>

              )}

            </div>

          )}


          {/* ----------------------------------- */}
          {/* SOCIAL MEDIA INTEGRATION */}
          {/* ----------------------------------- */}

          {activeTab === "social" && (
            <SocialMedia />
          )}

        </div>

      </main>

    </div>
  );
}

export default App;
