import React, { useState } from "react";
import { useParams } from "react-router-dom";

import { getProductInfo } from "../../services/Product";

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

  React.useEffect(() => {
    const fetchProduct = async () => {
      if (productID) {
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

  return (
    <main>
      <section id="product-info" className="flex gap-[3rem] justify-evenly">
        {loading ? (
          <div>Loading</div>
        ) : productInfo ? (
          <>
            <aside className="w-full max-w-[600px] h-[600px]">
              <figure>
                <img src={resolveImageUrl(productInfo.image_url)}></img>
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
        <div>⭐️⭐️⭐️⭐️⭐️</div>
        <TextField
          multiline={true}
          rows={4}
          maxRows={4}
          sx={{ width: "100%" }}
        />
        <Button variant="contained">Post Review</Button>
      </section>
    </main>
  );
}
