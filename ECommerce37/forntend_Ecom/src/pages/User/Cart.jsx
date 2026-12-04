import React, { useEffect, useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";

function Cart() {
  const [cartItems, setCartItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  const navigate = useNavigate();

  // Tax and delivery configuration
  const TAX_PERCENT = 5;
  const DELIVERY_CHARGE = 40;

  async function fetchCart() {
    try {
      setLoading(true);

      const res = await axios.get(
        "http://localhost:5000/user/cart/view",
        { withCredentials: true }
      );

      setCartItems(res.data.cart_items || []);
      setSummary(res.data.summary);
      setMessage("");
    } catch (error) {
      setCartItems([]);
      setSummary(null);
      setMessage(
        error.response?.data?.message || "Failed to load cart"
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCart();
  }, []);

  async function updateQuantity(itemid, quantity) {
    if (quantity <= 0) return;

    try {
      await axios.put(
        "http://localhost:5000/user/cart/update",
        { itemid, quantity },
        { withCredentials: true }
      );

      fetchCart();
    } catch (error) {
      alert(error.response?.data?.message || "Update failed");
    }
  }

  async function removeItem(itemid) {
    try {
      await axios.delete(
        `http://localhost:5000/user/cart/remove/${itemid}`,
        { withCredentials: true }
      );

      fetchCart();
    } catch (error) {
      alert(error.response?.data?.message || "Remove failed");
    }
  }

  // Calculate totals
  const subtotal = cartItems.reduce(
    (sum, item) => sum + Number(item.price) * Number(item.quantity),
    0
  );

  const tax = (subtotal * TAX_PERCENT) / 100;

  const delivery = cartItems.length > 0
    ? DELIVERY_CHARGE
    : 0;

  const grandTotal = subtotal + tax + delivery;

  if (loading) {
    return <h3 className="text-center mt-5">Loading Cart...</h3>;
  }

  return (
    <div className="container py-5">
      <h2 className="mb-4">My Shopping Cart</h2>

      {message && (
        <div className="alert alert-warning">{message}</div>
      )}

      {cartItems.length === 0 ? (
        <div className="alert alert-info">
          Your cart is empty.
        </div>
      ) : (
        <div className="row">

          {/* Cart Items */}
          <div className="col-lg-8">

            {cartItems.map((item) => (
              <div className="card mb-3 shadow-sm" key={item.itemid}>
                <div className="row g-0 align-items-center">

                  {/* Product Image */}
                  <div className="col-md-3 text-center p-2">
                    <img
                      src={
                          item.image
                          ? item.image
                          : "https://placehold.co/150x150?text=No+Image"
                        }

                      alt={item.itemname}
                      className="img-fluid rounded"
                      style={{
                        width: "140px",
                        height: "140px",
                        objectFit: "contain"
                      }}
                    />
                  </div>

                  {/* Product Details */}
                  <div className="col-md-9">
                    <div className="card-body">

                      <h5>{item.itemname}</h5>

                      <p className="text-muted">
                        Price: ₹{Number(item.price).toFixed(2)}
                      </p>

                      <div className="d-flex align-items-center mb-2">

                        <button
                          className="btn btn-danger btn-sm"
                          disabled={item.quantity <= 1}
                          onClick={() =>
                            updateQuantity(
                              item.itemid,
                              item.quantity - 1
                            )
                          }
                        >
                          -
                        </button>

                        <span className="mx-3">
                          {item.quantity}
                        </span>

                        <button
                          className="btn btn-success btn-sm"
                          onClick={() =>
                            updateQuantity(
                              item.itemid,
                              item.quantity + 1
                            )
                          }
                        >
                          +
                        </button>

                      </div>

                      <h6>
                        Total: ₹
                        {(
                          Number(item.price) *
                          Number(item.quantity)
                        ).toFixed(2)}
                      </h6>

                      <button
                        className="btn btn-outline-danger btn-sm mt-2"
                        onClick={() => removeItem(item.itemid)}
                      >
                        Remove
                      </button>

                    </div>
                  </div>

                </div>
              </div>
            ))}

          </div>

          {/* Price Summary */}
          <div className="col-lg-4">

            <div className="card shadow-sm p-4">

              <h4 className="mb-3">Order Summary</h4>

              <div className="d-flex justify-content-between mb-3">
                <span>Subtotal</span>
                <span>₹{subtotal.toFixed(2)}</span>
              </div>

              <div className="d-flex justify-content-between mb-3">
                <span>Tax ({TAX_PERCENT}%)</span>
                <span>₹{tax.toFixed(2)}</span>
              </div>

              <div className="d-flex justify-content-between mb-3">
                <span>Delivery Charges</span>
                <span>₹{delivery.toFixed(2)}</span>
              </div>

              <hr />

              <div className="d-flex justify-content-between mb-3">
                <h5>Grand Total</h5>
                <h5 className="text-success">
                  ₹{grandTotal.toFixed(2)}
                </h5>
              </div>

              <button
                className="btn btn-primary w-100"
                onClick={() =>
                  navigate("/payment", {
                    state: {
                      type: "cart",
                      subtotal,
                      tax,
                      delivery,
                      grand_total: grandTotal
                    }
                  })
                }
              >
                Proceed to Payment
              </button>

            </div>

          </div>

        </div>
      )}
    </div>
  );
}

export default Cart;