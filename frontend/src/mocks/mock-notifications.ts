export type NotificationItem = {
  id: string;
  title: string;
  detail: string;
  channel: "In-app";
  sentAt: string;
  status: "ส่งแล้ว" | "ตั้งเวลาแล้ว";
};

export const notifications: NotificationItem[] = [
];

export async function getNotifications() {
  return notifications;
}
