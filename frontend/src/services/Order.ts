import { BACKEND_URL } from "../constants";

export interface IOrderItem {
  product_id: number;
  slug: string | null;
  product_name: string;
  image_url: string | null;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface IOrder {
  id: number;
  created_at: string;
  item_count: number;
  total: number;
  items: IOrderItem[];
}

export const getMyOrders = async (): Promise<IOrder[]> => {
  const token = localStorage.getItem("accessToken");
  const res = await fetch(`${BACKEND_URL}/orders`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (res.status === 401) {
    localStorage.removeItem("accessToken");
    window.location.assign("/login");
    throw new Error("Please log in to view your orders");
  }
  if (!res.ok) throw new Error("Could not load your orders");
  return res.json();
};
