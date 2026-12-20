import { useEffect, useState } from "react";
import {
  getIncidentMedia,
  getVerifications,
  uploadAfterRepair,
  submitCitizenVerificationResponse,
  reviewVerification,
  getMediaUrl,
} from "../services/api";

function Verification({ incidents = [] }) {
  const [incidentId, setIncidentId] = useState("");
  const [media, setMedia] = useState([]);
  const [records, setRecords] = useState([]);
  const [beforeMediaId, setBeforeMediaId] = useState("");
  const [afterFile, setAfterFile] = useState(null);
  const [remarks, setRemarks] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadData(id) {
    if (!id) return;
    try {
      const [mediaData, verificationData] = await Promise.all([
        getIncidentMedia(id),
        getVerifications(id),
      ]);
      const files = Array.isArray(mediaData.media) ? mediaData.media : [];
      setMedia(files);
      setBeforeMediaId((current) => {
        if (current && files.some((item) => String(item.id) === String(current) && item.media_purpose === "original" && item.file_type === "image")) return current;
        const first = files.find((item) => item.media_purpose === "original" && item.file_type === "image");
        return first ? String(first.id) : "";
      });
      setRecords(Array.isArray(verificationData.verifications) ? verificationData.verifications : []);
    } catch (err) {
      setError(err.message || "Could not load verification data.");
    }
  }

  useEffect(() => {
    if (incidentId) loadData(incidentId);
    else {
      setMedia([]);
      setRecords([]);
      setBeforeMediaId("");
    }
  }, [incidentId]);

  async function handleUpload(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!incidentId || !beforeMediaId || !afterFile) {
      setError("Select an incident, an original image, and an after-repair image.");
      return;
    }
    setLoading(true);
    try {
      const result = await uploadAfterRepair(incidentId, beforeMediaId, afterFile, remarks);
      setMessage(result.message || "After-repair image uploaded successfully.");
      setAfterFile(null);
      setRemarks("");
      event.target.reset();
      await loadData(incidentId);
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleCitizenResponse(id, fixed) {
    const citizenRemarks = window.prompt("Add an optional comment:") || "";
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const result = await submitCitizenVerificationResponse(id, fixed, citizenRemarks);
      setMessage(result.message || "Citizen response saved.");
      await loadData(incidentId);
    } catch (err) {
      setError(err.message || "Could not save citizen response.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAdminReview(id, approved) {
    const confirmed = window.confirm(
      approved
        ? "Approve this repair and mark the incident Resolved?"
        : "Reject this repair verification?"
    );
    if (!confirmed) return;
    const adminRemarks = window.prompt("Enter review remarks (optional):") || "";
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const result = await reviewVerification(id, approved, adminRemarks);
      setMessage(result.message || "Admin review saved.");
      await loadData(incidentId);
    } catch (err) {
      setError(err.message || "Could not save admin review.");
    } finally {
      setLoading(false);
    }
  }

  const originalImages = media.filter(
    (item) => item.media_purpose === "original" && item.file_type === "image"
  );

  return (
    <div className="workspace-panel">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>Before-and-After Repair Verification</h3>
            <p>Upload repair evidence, collect citizen feedback, and review the result.</p>
          </div>
        </div>

        {error && <div className="alert error-alert">{error}</div>}
        {message && <div className="alert success-alert">{message}</div>}

        <label htmlFor="verificationIncident">Select incident</label>
        <select
          id="verificationIncident"
          className="form-control"
          value={incidentId}
          onChange={(event) => setIncidentId(event.target.value)}
        >
          <option value="">Choose an incident</option>
          {incidents.map((incident) => (
            <option key={incident.id} value={incident.id}>
              #{incident.id} - {incident.hazard_type || "Road incident"} - {incident.status || ""}
            </option>
          ))}
        </select>

        {incidentId && (
          <>
            <form onSubmit={handleUpload} className="form-grid" style={{ marginTop: 20 }}>
              <div className="form-group">
                <label htmlFor="beforeMedia">Original incident image</label>
                <select
                  id="beforeMedia"
                  className="form-control"
                  value={beforeMediaId}
                  onChange={(event) => setBeforeMediaId(event.target.value)}
                >
                  <option value="">Choose original image</option>
                  {originalImages.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.file_name} (ID: {item.id})
                    </option>
                  ))}
                </select>
                {originalImages.length === 0 && (
                  <p className="notice">No original image is available for this incident.</p>
                )}
              </div>

              <div className="form-group">
                <label htmlFor="afterRepairFile">After-repair image</label>
                <input
                  id="afterRepairFile"
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                  onChange={(event) => setAfterFile(event.target.files?.[0] || null)}
                />
              </div>

              <div className="form-group">
                <label htmlFor="verificationRemarks">Remarks (optional)</label>
                <textarea
                  id="verificationRemarks"
                  className="form-control"
                  rows="3"
                  value={remarks}
                  onChange={(event) => setRemarks(event.target.value)}
                  placeholder="Describe the repair or upload conditions"
                />
              </div>

              <button className="primary-btn" type="submit" disabled={loading || originalImages.length === 0}>
                {loading ? "Please wait..." : "Upload and Compare Images"}
              </button>
            </form>

            <p className="notice" style={{ marginTop: 12 }}>
              The similarity score is a basic pixel-based visual estimate. Different camera angles or lighting can affect it; it does not prove the road is repaired.
            </p>
          </>
        )}
      </section>

      {incidentId && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Verification History</h3>
              <p>{records.length} verification record(s)</p>
            </div>
            <button className="secondary-btn" type="button" onClick={() => loadData(incidentId)} disabled={loading}>Refresh</button>
          </div>

          {records.length === 0 ? (
            <p>No repair verification records yet.</p>
          ) : records.map((record) => (
            <div className="output-box" key={record.id} style={{ marginBottom: 16 }}>
              <h4>Verification #{record.id}</h4>
              <p><strong>Status:</strong> {record.verification_status}</p>
              <p><strong>Visual similarity:</strong> {record.similarity_score ?? "Not available"}%</p>
              <div className="media-preview" style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
                {record.before_image && (
                  <div>
                    <p><strong>Before repair</strong></p>
                    <img src={getMediaUrl(record.before_image)} alt="Before repair" style={{ width: 220, maxWidth: "100%", borderRadius: 8 }} />
                  </div>
                )}
                {record.after_image && (
                  <div>
                    <p><strong>After repair</strong></p>
                    <img src={getMediaUrl(record.after_image)} alt="After repair" style={{ width: 220, maxWidth: "100%", borderRadius: 8 }} />
                  </div>
                )}
              </div>
              {record.remarks && <p><strong>Remarks:</strong> {record.remarks}</p>}

              {record.verification_status === "Awaiting Citizen Confirmation" && (
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
                  <button className="primary-btn" disabled={loading} onClick={() => handleCitizenResponse(record.id, true)}>Citizen: Road is Fixed</button>
                  <button className="secondary-btn" disabled={loading} onClick={() => handleCitizenResponse(record.id, false)}>Citizen: Still Not Fixed</button>
                </div>
              )}

              {record.verification_status === "Citizen Confirmed Fixed" && (
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
                  <button className="primary-btn" disabled={loading} onClick={() => handleAdminReview(record.id, true)}>Admin: Approve Repair</button>
                  <button className="secondary-btn" disabled={loading} onClick={() => handleAdminReview(record.id, false)}>Admin: Reject Repair</button>
                </div>
              )}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

export default Verification;
