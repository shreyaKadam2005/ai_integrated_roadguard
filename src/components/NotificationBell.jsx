
import { useEffect, useState } from "react";

import {
  getNotifications,
  markNotificationRead,
  markAllNotificationsRead,
} from "../services/api";



function NotificationBell({ userId = 1 }) {
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [isOpen, setIsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadNotifications() {
    try {
      setLoading(true);
      setError("");

      const data = await getNotifications(userId);

      setNotifications(data.notifications || []);
      setUnreadCount(data.unread_count || 0);
    } catch (err) {
      setError(err.message || "Unable to load notifications.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadNotifications();

    const interval = setInterval(() => {
      loadNotifications();
    }, 30000);

    return () => clearInterval(interval);
  }, [userId]);

  async function handleMarkRead(notificationId) {
    try {
      await markNotificationRead(notificationId, userId);
      await loadNotifications();
    } catch (err) {
      setError(err.message || "Unable to update notification.");
    }
  }

  async function handleMarkAllRead() {
    try {
      await markAllNotificationsRead(userId);
      await loadNotifications();
    } catch (err) {
      setError(err.message || "Unable to update notifications.");
    }
  }

  function formatDate(dateValue) {
    if (!dateValue) return "Date unavailable";

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
      return "Date unavailable";
    }

    return date.toLocaleString();
  }

  return (
    <div className="notification-wrapper">
      <button
        type="button"
        className="notification-bell-button"
        onClick={() => {
          setIsOpen((previous) => !previous);

          if (!isOpen) {
            loadNotifications();
          }
        }}
        aria-label="Open notifications"
      >
        <span className="notification-bell-icon">🔔</span>

        {unreadCount > 0 && (
          <span className="notification-badge">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <div className="notification-dropdown">
          <div className="notification-header">
            <div>
              <h3>Notifications</h3>
              <span>{unreadCount} unread</span>
            </div>

            <button
              type="button"
              className="notification-close"
              onClick={() => setIsOpen(false)}
              aria-label="Close notifications"
            >
              ×
            </button>
          </div>

          {unreadCount > 0 && (
            <button
              type="button"
              className="mark-all-read"
              onClick={handleMarkAllRead}
            >
              Mark all as read
            </button>
          )}

          {error && (
            <div className="notification-error">
              {error}
            </div>
          )}

          <div className="notification-list">
            {loading && notifications.length === 0 ? (
              <div className="notification-empty">
                Loading notifications...
              </div>
            ) : notifications.length === 0 ? (
              <div className="notification-empty">
                <span>🔕</span>
                <strong>No notifications yet</strong>
                <small>Updates about your incidents will appear here.</small>
              </div>
            ) : (
              notifications.map((item) => (
                <div
                  key={item.id}
                  className={`notification-item ${
                    item.is_read ? "read" : "unread"
                  }`}
                >
                  <div className="notification-item-content">
                    <div className="notification-item-title">
                      <strong>{item.title}</strong>

                      {!item.is_read && (
                        <span className="unread-dot" />
                      )}
                    </div>

                    <p>{item.message}</p>

                    <small>
                      {item.notification_type || "General"} ·{" "}
                      {formatDate(item.created_at)}
                    </small>
                  </div>

                  {!item.is_read && (
                    <button
                      type="button"
                      className="notification-read-button"
                      onClick={() => handleMarkRead(item.id)}
                    >
                      Mark read
                    </button>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="notification-footer">
            <button
              type="button"
              onClick={loadNotifications}
            >
              ↻ Refresh notifications
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default NotificationBell;
