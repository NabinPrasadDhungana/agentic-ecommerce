import { BACKEND_URL } from "../constants";

export interface IReview {
  id: number;
  product_id: number;
  rating: number;
  content: string;
  author: string;
}

export const getReviews = async (slug: string): Promise<IReview[]> => {
  try {
    const res = await fetch(`${BACKEND_URL}/product/${slug}/review`);
    return res.ok ? await res.json() : [];
  } catch {
    return [];
  }
};

export const postReview = async (
  slug: string,
  rating: number,
  content: string
): Promise<IReview> => {
  const token = localStorage.getItem("accessToken");
  let res: Response;
  try {
    res = await fetch(`${BACKEND_URL}/product/${slug}/review`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ rating, content }),
    });
  } catch {
    throw new Error("Could not reach the server");
  }
  if (res.status === 401) {
    localStorage.removeItem("accessToken");
    window.location.assign("/login");
    throw new Error("Please log in to post a review");
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(body?.detail || "Could not post review");
  }
  return body as IReview;
};

export const getProductInfo = async (productID: string) => {
  try {
    const response = await fetch(`${BACKEND_URL}/products/${productID}`).then(
      (res) => {
        if (res.ok) {
          return res.json();
        } else {
          return null;
        }
      }
    );
    return response;
  } catch (err) {
    console.error("Error fetching product information");
  }
};

interface IGetProductList {
  page: Number;
  limit: Number;
  category?: string;
  type?: string;
  sale?: boolean;
  sort?: string;
  color?: string;
  fit?: string;
}

export const getProductList = async ({
  page,
  limit,
  category,
  type,
  sale,
  sort,
  color,
  fit,
}: IGetProductList) => {
  try {
    const params = new URLSearchParams({ page: String(page), limit: String(limit) });
    if (category) params.set("category", category);
    if (type) params.set("type", type);
    if (sale) params.set("sale", "true");
    if (sort) params.set("sort", sort);
    if (color) params.set("color", color);
    if (fit) params.set("fit", fit);
    const response = await fetch(
      `${BACKEND_URL}/products?${params.toString()}`
    ).then((res) => {
      if (res.ok) {
        return res.json();
      } else {
        return null;
      }
    });
    return response;
  } catch (err) {
    console.error("Error fetching product information");
  }
};
