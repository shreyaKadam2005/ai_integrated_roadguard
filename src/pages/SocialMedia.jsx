
import { useEffect, useState } from "react";

import {
  getIncidents,
  getIncidentMedia,
  generateSocialPost,
  getSocialPosts,
  updateSocialPost,
} from "../services/api";

const BASE_URL = "http://127.0.0.1:8000";

function SocialMedia() {
  const [incidents, setIncidents] = useState([]);
  const [selectedIncident, setSelectedIncident] = useState("");
  const [posts, setPosts] = useState([]);
  const [currentPost, setCurrentPost] = useState(null);
  const [postContent, setPostContent] = useState("");
  const [incidentImage, setIncidentImage] = useState("");

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [imageLoading, setImageLoading] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // Load incidents
  useEffect(() => {
    loadIncidents();
  }, []);

  async function loadIncidents() {
    try {
      const data = await getIncidents();

      const incidentList = Array.isArray(data)
        ? data
        : data.incidents || [];

      setIncidents(incidentList);

      if (incidentList.length > 0) {
        setSelectedIncident(String(incidentList[0].id));
      }
    } catch (err) {
      setError(err.message || "Could not load incidents.");
    }
  }

  // Load social posts and incident images
  useEffect(() => {
    if (!selectedIncident) {
      setPosts([]);
      setIncidentImage("");
      return;
    }

    loadPosts(selectedIncident);
    loadIncidentImage(selectedIncident);
  }, [selectedIncident]);

  async function loadIncidentImage(incidentId) {
    try {
      setImageLoading(true);
      setIncidentImage("");

      const data = await getIncidentMedia(incidentId);

      const mediaList = data.media || [];

      // Find the latest uploaded image.
      const image = mediaList.find(
        (item) => item.file_type === "image"
      );

      if (image?.file_path) {
        const imagePath = image.file_path.replace(/\\/g, "/");

        setIncidentImage(
          `${BASE_URL}/${imagePath}`
        );
      } else {
        setIncidentImage("");
      }
    } catch (err) {
      console.error("Could not load incident image:", err);
      setIncidentImage("");
    } finally {
      setImageLoading(false);
    }
  }

  async function loadPosts(incidentId) {
    try {
      setError("");

      const data = await getSocialPosts(incidentId);
      const postList = data.posts || [];

      setPosts(postList);

      if (currentPost) {
        const updated = postList.find(
          (post) => post.id === currentPost.id
        );

        if (updated) {
          setCurrentPost(updated);
          setPostContent(updated.post_content);
        }
      }
    } catch (err) {
      setError(
        err.message || "Could not load social media history."
      );
    }
  }

  // Generate social media draft
  async function handleGenerate() {
    if (!selectedIncident) {
      setError("Please select an incident first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setCurrentPost(null);
      setPostContent("");

      const data = await generateSocialPost(
        Number(selectedIncident)
      );

      setCurrentPost(data.post);
      setPostContent(data.post.post_content);

      setMessage("Social media draft generated successfully!");

      await loadPosts(selectedIncident);
    } catch (err) {
      setError(
        err.message || "Could not generate social media post."
      );
    } finally {
      setLoading(false);
    }
  }

  // Save edited draft
  async function handleSave() {
    if (!currentPost) return;

    if (!postContent.trim()) {
      setError("Post content cannot be empty.");
      return;
    }

    if (postContent.length > 280) {
      setError("Post cannot exceed 280 characters.");
      return;
    }

    try {
      setSaving(true);
      setError("");
      setMessage("");

      const data = await updateSocialPost(
        currentPost.id,
        postContent.trim()
      );

      setCurrentPost(data.post);
      setPostContent(data.post.post_content);

      setMessage("Draft updated successfully!");

      await loadPosts(selectedIncident);
    } catch (err) {
      setError(err.message || "Could not update draft.");
    } finally {
      setSaving(false);
    }
  }

  // Copy post
  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(postContent);

      setMessage("Post copied to clipboard!");
      setError("");
    } catch {
      setError("Could not copy the post.");
    }
  }

  // Select an old post
  function handleSelectPost(post) {
    setCurrentPost(post);
    setPostContent(post.post_content);
    setMessage("");
    setError("");
  }

  const selectedIncidentData = incidents.find(
    (incident) => String(incident.id) === selectedIncident
  );

  const characterCount = postContent.length;

  function formatDate(dateValue) {
    if (!dateValue) return "Draft preview";

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
      return "Draft preview";
    }

    return date.toLocaleString();
  }

  // X-style post component
  function PostCard({ post, content, imageUrl }) {
    return (
      <article className="x-post-card">

        <div className="x-post-header">
          <div className="x-profile-avatar">
            RG
          </div>

          <div className="x-profile-details">
            <div className="x-profile-name">
              RoadGuard AI
              <span className="x-verified">✓</span>
              <span className="x-post-handle">
                @RoadGuardAI
              </span>
            </div>

            <div className="x-post-date">
              {post
                ? formatDate(post.created_at)
                : "Draft preview"}
            </div>
          </div>

          <span className="x-post-menu">•••</span>
        </div>

        <div className="x-post-content">
          {content || "Your post will appear here."}
        </div>

        {/* ACTUAL UPLOADED INCIDENT IMAGE */}
        {imageUrl && (
          <div className="x-post-image-wrapper">
            <img
              src={imageUrl}
              alt="Uploaded road hazard for this incident"
              className="x-post-image"
              onError={(event) => {
                event.currentTarget.style.display = "none";
              }}
            />
          </div>
        )}

        <div className="x-post-incident">
          <span>ROADGUARD AI</span>

          <span>
            {selectedIncidentData?.incident_code || "Road incident"}
          </span>
        </div>

        <div className="x-post-actions">
          <span>♡ <small>Reply</small></span>
          <span>↻ <small>Repost</small></span>
          <span>♡ <small>Like</small></span>
          <span>↗ <small>Share</small></span>
        </div>

        <div className="x-post-footer">
          <span>
            <span className="x-status-dot" />
            {post?.status || "Draft"}
          </span>

          <span>
            {post ? `Post #${post.id}` : "Preview only"}
          </span>
        </div>

      </article>
    );
  }

  return (
    <div className="social-media-page">

      {/* PAGE HEADER */}
      <div className="page-header social-page-header">
        <div>
          <h1>Social Media Integration</h1>

          <p>
            Share road safety awareness and bring public attention
            to reported road hazards.
          </p>
        </div>

        <span className="social-platform-badge">
          𝕏 &nbsp; X / Twitter
        </span>
      </div>

      {/* INCIDENT SELECTION */}
      <section className="social-card">

        <div className="social-section-heading">
          <div>
            <h2>Create a Social Media Post</h2>
            <p>
              Select an incident to generate an awareness post.
            </p>
          </div>

          <span className="social-step-number">01</span>
        </div>

        <label htmlFor="socialIncident">
          Select Road Incident
        </label>

        <select
          id="socialIncident"
          value={selectedIncident}
          onChange={(e) => {
            setSelectedIncident(e.target.value);
            setCurrentPost(null);
            setPostContent("");
            setMessage("");
            setError("");
          }}
          disabled={incidents.length === 0}
        >
          {incidents.length === 0 && (
            <option value="">
              No incidents available
            </option>
          )}

          {incidents.map((incident) => (
            <option key={incident.id} value={incident.id}>
              {incident.incident_code} - {incident.hazard_type}
            </option>
          ))}
        </select>

        {selectedIncidentData && (
          <div className="social-incident-info">

            <div>
              <span>Incident ID</span>
              <strong>
                {selectedIncidentData.incident_code}
              </strong>
            </div>

            <div>
              <span>Hazard Type</span>
              <strong>
                {selectedIncidentData.hazard_type}
              </strong>
            </div>

            <div>
              <span>Severity</span>
              <strong>
                {selectedIncidentData.severity}
              </strong>
            </div>

          </div>
        )}

        <button
          className="social-primary-btn"
          onClick={handleGenerate}
          disabled={!selectedIncident || loading}
        >
          {loading
            ? "Generating Post..."
            : "✦ Generate Social Media Post"}
        </button>

      </section>

      {/* SUCCESS AND ERROR */}
      {message && (
        <div className="social-success-message">
          ✓ &nbsp; {message}
        </div>
      )}

      {error && (
        <div className="social-error-message">
          ⚠ &nbsp; {error}
        </div>
      )}

      {/* POST PREVIEW */}
      {currentPost && (
        <section className="social-card">

          <div className="social-section-heading">
            <div>
              <h2>Post Preview</h2>
              <p>
                This is how your post will appear on X.
              </p>
            </div>

            <span className="social-step-number">02</span>
          </div>

          {imageLoading ? (
            <p className="social-image-message">
              Loading incident image...
            </p>
          ) : !incidentImage ? (
            <p className="social-image-message">
              No uploaded image found for this incident.
              Upload an incident image to display it here.
            </p>
          ) : null}

          <div className="x-preview-wrapper">
            <PostCard
              post={currentPost}
              content={postContent}
              imageUrl={incidentImage}
            />
          </div>

          {/* EDIT POST */}
          <div className="social-editor-area">

            <div className="social-editor-title">
              <div>
                <h3>Edit Your Post</h3>
                <p>
                  Make changes before saving your draft.
                </p>
              </div>

              <span className="social-draft-badge">
                {currentPost.status}
              </span>
            </div>

            <textarea
              value={postContent}
              onChange={(e) => {
                setPostContent(e.target.value);
                setMessage("");
                setError("");
              }}
              maxLength={280}
              rows={5}
              placeholder="Write your social media post..."
            />

            <div className="social-character-count">
              <span>Maximum 280 characters</span>

              <strong
                className={
                  characterCount > 280 ? "count-error" : ""
                }
              >
                {characterCount}/280
              </strong>
            </div>

            <div className="social-actions">

              <button
                className="social-secondary-btn"
                onClick={handleCopy}
                disabled={!postContent.trim()}
              >
                ▢ Copy Post
              </button>

              <button
                className="social-primary-btn"
                onClick={handleSave}
                disabled={
                  saving ||
                  !postContent.trim() ||
                  characterCount > 280 ||
                  currentPost.status !== "Draft"
                }
              >
                {saving ? "Saving..." : "Save Edited Draft"}
              </button>

            </div>

          </div>

          <div className="social-warning">
            <strong>Draft only:</strong> Nothing has been
            published to X / Twitter.
          </div>

        </section>
      )}

     {/* SINGLE POST */}
<section className="social-card">

  <div className="social-section-heading">
    <div>
      <h2>Social Media Post</h2>
      <p>Your generated and edited draft.</p>
    </div>

    <span className="social-step-number">03</span>
  </div>

  {posts.length === 0 ? (

    <div className="social-empty">
      <div className="social-empty-icon">𝕏</div>
      <strong>No social media post yet</strong>
      <p>Generate a post to see it here.</p>
    </div>

  ) : (

    <div className="social-history-item">

      <PostCard
        post={posts[0]}
        content={posts[0].post_content}
        imageUrl={incidentImage}
      />

      <div className="social-history-controls">

        <span className="social-history-date">
          Created: {formatDate(posts[0].created_at)}
        </span>

        <button
          className="social-view-btn"
          onClick={() => handleSelectPost(posts[0])}
        >
          View / Edit Draft
        </button>

      </div>

    </div>

  )}

</section>

    </div>
  );
}

export default SocialMedia;
