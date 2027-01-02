import React, { useState } from "react";
import { useParams } from "react-router-dom";

import { getProductInfo, getReviews, postReview, IReview } from "../../services/Product";

import AddToCart from "../../components/ui/buttons/AddToCart/AddToCart";
import RadioProduct from "../../components/ui/buttons/RadioProduct/RadioProduct";

import { Typography } from "@mui/material";
import { TextField, Button } from "@mui/material";
import { resolveImageUrl } from "../../constants";

import { Product, IProductSize } from "../../types/types";

export default function ProductPage() {
  const { productID } = useParams();
  const [productInfo, setProductInfo] = useState<Product>();
  const [sizeId, setSizeId] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [reviews, setReviews] = useState<IReview[]>([]);
  const [rating, setRating] = useState(5);
  const [reviewText, setReviewText] = useState("");
  const [posting, setPosting] = useState(false);
  const [reviewStatus, setReviewStatus] = useState<{
    kind: "ok" | "error";
    text: string;
  } | null>(null);

  React.useEffect(() => {
    const fetchProduct = async () => {
      if (productID) {
        getReviews(productID).then(setReviews);
        const response = await getProductInfo(productID);
        if (!response) {
          setLoading(false);
          return;
        }
        const product = new Product(response);
        setProductInfo(product);
        // Default to the first size that can actually be bought
        const firstAvailable = product.sizes.find((s) => s.stock_quantity > 0);
        setSizeId(firstAvailable ? firstAvailable.size_id : null);
        setLoading(false);
      }
    };

    fetchProduct();
  }, [productID]);

  const sizeOptions = productInfo?.sizes.map((s: IProductSize) => s.size) ?? [];
  const selectedSize = productInfo?.sizes.find((s) => s.size_id === sizeId);
  const averageRating = reviews.length
    ? reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length
    : null;

  async function handlePostReview() {
    if (!productID || posting || !reviewText.trim()) return;
    setPosting(true);
    setReviewStatus(null);
    try {
      const posted = await postReview(productID, rating, reviewText.trim());
      setReviews((prev) => [posted, ...prev]);
      setReviewText("");
      setReviewStatus({ kind: "ok", text: "Review posted" });
    } catch (err) {
      setReviewStatus({
        kind: "error",
        text: err instanceof Error ? err.message : "Could not post review",
      });
    } finally {
      setPosting(false);
    }
  }

  return (
    <main>
      <section id="product-info" className="flex gap-[3rem] justify-evenly">
        {loading ? (
          <div>Loading</div>
        ) : productInfo ? (
          <>
            <aside className="w-full max-w-[600px] h-[600px]">
              <figure>
                <img
                  src={resolveImageUrl(productInfo.image_url)}
                  alt={productInfo.product_name}
                />
              </figure>
            </aside>
            <section
              id="purchase-info"
              className="w-full max-w-[400px] h-[600px] pt-2 px-0 flex flex-col gap-4"
            >
              <div className="flex flex-col gap-2">
                <h2 className="text-2xl font-semibold">
                  {productInfo.product_name}
                </h2>
                <div>⭐️⭐️⭐️⭐️⭐️</div>
                <h3 className="text-xl">
                  {productInfo.sale_price ? (
                    <s>${productInfo.price}</s>
                  ) : (
                    `$${productInfo.price}`
                  )}
                </h3>
                {productInfo.sale_price && (
                  <h3 className="text-xl text-red-500">
                    SALE ${productInfo.sale_price}
                  </h3>
                )}
                <p className="text-sm text-black/70">{productInfo.blurb}</p>
              </div>
              <hr></hr>
              <div className="flex flex-col gap-2">
                <h4 className="text-sm text-black/70">Size:</h4>
                {sizeOptions.length ? (
                  <RadioProduct
                    value={sizeOptions}
                    selected={selectedSize?.size}
                    setState={(label: string) => {
                      const match = productInfo.sizes.find((s) => s.size === label);
                      setSizeId(match ? match.size_id : null);
                    }}
                  />
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    No sizes available
                  </Typography>
                )}
                {selectedSize && selectedSize.stock_quantity <= 5 && (
                  <Typography variant="caption" color="error">
                    Only {selectedSize.stock_quantity} left
                  </Typography>
                )}
              </div>
              <hr></hr>
              <div className="flex flex-col gap-2">
                <AddToCart product={productInfo} sizeId={sizeId} />
              </div>
              <hr></hr>
              <div className="flex flex-col gap-2">
                <h4 className="text-md">Description</h4>
                <p className="text-sm text-black/70">
                  {productInfo.description || productInfo.blurb}
                </p>
              </div>
            </section>
          </>
        ) : (
          <div>Product Not Found</div>
        )}
      </section>
      <section id="review-section">
        <Typography order={3} variant="h5">
          Hear from our community
        </Typography>
        <div>
          {averageRating !== null
            ? "★".repeat(Math.round(averageRating)) +
              "☆".repeat(5 - Math.round(averageRating))
            : "⭐️⭐️⭐️⭐️⭐️"}
        </div>
        <div className="flex items-center gap-1 my-2" role="group" aria-label="rating">
          {[1, 2, 3, 4, 5].map((star) => (
            <button
              key={star}
              type="button"
              aria-label={`rate ${star} star${star > 1 ? "s" : ""}`}
              onClick={() => setRating(star)}
              style={{ fontSize: 24, lineHeight: 1 }}
            >
              {star <= rating ? "⭐️" : "☆"}
            </button>
          ))}
        </div>
        <TextField
          multiline={true}
          rows={4}
          maxRows={4}
          sx={{ width: "100%" }}
          placeholder="Share your thoughts"
          value={reviewText}
          onChange={(e) => setReviewText(e.target.value)}
        />
        <div className="flex items-center gap-3 mt-2">
          <Button
            variant="contained"
            onClick={handlePostReview}
            disabled={posting || !reviewText.trim()}
          >
            {posting ? "Posting…" : "Post Review"}
          </Button>
          {reviewStatus && (
            <Typography
              variant="caption"
              color={reviewStatus.kind === "error" ? "error" : "success"}
            >
              {reviewStatus.text}
            </Typography>
          )}
        </div>
        <div className="flex flex-col gap-3 mt-4">
          {reviews.map((review) => (
            <div key={review.id} className="border p-3">
              <Typography fontWeight={600}>
                {review.author} {"★".repeat(review.rating)}
                {"☆".repeat(5 - review.rating)}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {review.content}
              </Typography>
            </div>
          ))}
          {reviews.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              No reviews yet — be the first to share your thoughts.
            </Typography>
          )}
        </div>
      </section>
    </main>
  );
}
