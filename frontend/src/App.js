import React, { useState, useEffect, useRef } from "react";
import { Routes, Route, Link, useParams } from "react-router-dom";
import "./styles.css";

// ── Nav ────────────────────────────────────────────────────────────────────

function Nav() {
  return (
    <nav className="main-nav">
      <Link to="/" className="nav-logo">
        📢 Electronics Store Ad Campaign
      </Link>
      <div className="nav-links">
        <Link to="/">Home</Link>
      </div>
    </nav>
  );
}

// ── useImagePreview ────────────────────────────────────────────────────────

function useImagePreview() {
  const [previewUrl, setPreviewUrl] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (e) => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    const file = e.target.files[0];
    setPreviewUrl(file ? URL.createObjectURL(file) : null);
  };

  const clearPreview = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return { previewUrl, fileInputRef, handleFileChange, clearPreview };
}

// ── PageLoader ─────────────────────────────────────────────────────────────

function PageLoader({ loading, error, children }) {
  if (error) {
    return (
      <main className="page">
        <p className="error-message">{error}</p>
        <Link to="/" className="back-link">
          ← Back to Home
        </Link>
      </main>
    );
  }
  if (loading) {
    return (
      <main className="page">
        <p>Loading…</p>
      </main>
    );
  }
  return children();
}

// ── JsonUploadButton ───────────────────────────────────────────────────────

function JsonUploadButton({ endpoint, onSuccess, label = "Upload JSON" }) {
  const inputRef = useRef(null);
  const [uploading, setUploading] = useState(false);

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      const payload = Array.isArray(parsed) ? parsed : [parsed];

      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (res.ok) {
        onSuccess(data);
      } else {
        alert("Upload error: " + (data.error || "Unknown error."));
      }
    } catch (err) {
      alert("Failed to read or parse JSON file: " + err.message);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  return (
    <>
      <input
        type="file"
        accept=".json,application/json"
        ref={inputRef}
        style={{ display: "none" }}
        onChange={handleFileChange}
      />
      <button
        className="btn-secondary"
        onClick={() => inputRef.current?.click()}
        disabled={uploading}
      >
        {uploading ? "Uploading…" : label}
      </button>
    </>
  );
}

// ── ProductModal ───────────────────────────────────────────────────────────

function ProductModal({ onSave, onClose }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const { previewUrl, fileInputRef, handleFileChange } = useImagePreview();
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    await onSave({
      name,
      description,
      imageFile: fileInputRef.current?.files[0] ?? null,
    });
    setSaving(false);
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>New Product</h2>
          <button type="button" className="modal-close" onClick={onClose}>
            &times;
          </button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="modal-product-name">Name</label>
            <input
              id="modal-product-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              autoFocus
            />
          </div>
          <div className="form-group">
            <label htmlFor="modal-product-desc">Description</label>
            <textarea
              id="modal-product-desc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              required
            />
          </div>
          <div className="form-group">
            <label htmlFor="modal-product-image">
              Default Image
              <span className="field-hint">
                {" "}
                — optional, png, jpg, gif, webp
              </span>
            </label>
            {previewUrl && (
              <div
                className="product-image-preview"
                style={{ marginBottom: "0.75em" }}
              >
                <img src={previewUrl} alt="Preview" />
              </div>
            )}
            <input
              id="modal-product-image"
              type="file"
              accept="image/png,image/jpeg,image/gif,image/webp"
              ref={fileInputRef}
              onChange={handleFileChange}
            />
          </div>
          <div className="modal-actions">
            <button type="button" className="btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={saving}>
              {saving ? "Saving…" : "Save"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ── BriefModal ─────────────────────────────────────────────────────────────

function BriefModal({ onClose, onSaved }) {
  const [name, setName] = useState("");
  const [region, setRegion] = useState("");
  const [audience, setAudience] = useState("");
  const [message, setMessage] = useState("");
  const [selectedProductIds, setSelectedProductIds] = useState([]);
  const [allProducts, setAllProducts] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetch("/products")
      .then((r) => r.json())
      .then(setAllProducts)
      .catch(() => alert("Error loading products."));
  }, []);

  const toggleProduct = (id) => {
    setSelectedProductIds((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id],
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await fetch("/briefs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify([
          {
            name,
            target_region_market: region,
            target_audience: audience,
            campaign_message: message,
            product_ids: selectedProductIds,
          },
        ]),
      });
      const data = await res.json();
      if (res.ok) {
        onSaved();
        onClose();
      } else {
        alert("Error: " + (data.error || "Unknown error occurred."));
      }
    } catch {
      alert("There was an error submitting your brief.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>New Campaign Brief</h2>
          <button type="button" className="modal-close" onClick={onClose}>
            &times;
          </button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="brief-name">Name</label>
            <input
              id="brief-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              autoFocus
            />
          </div>
          <div className="form-group">
            <label htmlFor="brief-region">Target Region Market</label>
            <input
              id="brief-region"
              type="text"
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label htmlFor="brief-audience">Target Audience</label>
            <input
              id="brief-audience"
              type="text"
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label htmlFor="brief-message">Campaign Message</label>
            <textarea
              id="brief-message"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              rows={3}
              required
            />
          </div>
          <div className="form-group">
            <label>Products</label>
            {allProducts.length === 0 ? (
              <p className="hint">
                No products available. Create or import some first.
              </p>
            ) : (
              <ul className="product-checklist modal-checklist">
                {allProducts.map((product) => (
                  <li key={product.id}>
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={selectedProductIds.includes(product.id)}
                        onChange={() => toggleProduct(product.id)}
                      />
                      <span className="product-checklist-item">
                        {product.default_image ? (
                          <img
                            className="product-checklist-icon"
                            src={product.default_image.image_link}
                            alt={product.name}
                          />
                        ) : (
                          <span className="product-checklist-icon product-checklist-icon--empty" />
                        )}
                        <strong>{product.name}</strong>
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="modal-actions">
            <button type="button" className="btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary"
              disabled={submitting || selectedProductIds.length === 0}
            >
              {submitting ? "Submitting…" : "Submit Brief"}
            </button>
          </div>
          {selectedProductIds.length === 0 && allProducts.length > 0 && (
            <p
              className="hint"
              style={{ textAlign: "right", marginTop: "0.5em" }}
            >
              Select at least one product to submit.
            </p>
          )}
        </form>
      </div>
    </div>
  );
}

// ── ProductsSection ────────────────────────────────────────────────────────

function ProductsSection() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [generatingAll, setGeneratingAll] = useState(false);
  const [generateAllStatus, setGenerateAllStatus] = useState("");

  const loadProducts = async () => {
    try {
      const res = await fetch("/products");
      setProducts(await res.json());
    } catch {
      alert("Error loading products.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, []);

  const handleGenerateAll = async () => {
    setGeneratingAll(true);
    setGenerateAllStatus("Generating images…");
    try {
      const res = await fetch("/products/generate_missing_images", {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok) {
        alert("Error: " + (data.error || "Unknown error."));
        return;
      }
      await loadProducts();
      if (data.failed > 0) {
        alert(
          `Finished: ${data.generated} generated, ${data.failed} failed, ${data.skipped} already had images.`,
        );
      }
    } catch {
      alert("There was an error generating images.");
    } finally {
      setGeneratingAll(false);
      setGenerateAllStatus("");
    }
  };

  const handleSave = async ({ name, description, imageFile }) => {
    try {
      const res = await fetch("/products", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify([{ name, description }]),
      });
      const data = await res.json();
      if (!res.ok) {
        alert("Error: " + (data.error || "Unknown error."));
        return;
      }

      if (imageFile) {
        const newProductId = data[0].id;
        const formData = new FormData();
        formData.append("image", imageFile);
        const imgRes = await fetch(`/products/${newProductId}/default_image`, {
          method: "POST",
          body: formData,
        });
        if (!imgRes.ok) {
          const imgData = await imgRes.json();
          alert(
            "Product saved, but image upload failed: " +
              (imgData.error || "Unknown error."),
          );
        }
      }

      await loadProducts();
      setModalOpen(false);
    } catch {
      alert("There was an error saving the product.");
    }
  };

  return (
    <section>
      <div className="section-header">
        <h2>Products</h2>
        <div className="header-actions">
          <JsonUploadButton
            endpoint="/products"
            onSuccess={loadProducts}
            label="Upload JSON"
          />
          <button
            className="btn-secondary"
            onClick={handleGenerateAll}
            disabled={generatingAll || loading || products.length === 0}
          >
            ✨ Auto-gen Missing Images
          </button>
          <button className="btn-primary" onClick={() => setModalOpen(true)}>
            + New Product
          </button>
        </div>
      </div>
      {generateAllStatus && (
        <p className="hint" style={{ marginBottom: "0.75em" }}>
          {generateAllStatus}
        </p>
      )}

      {loading ? (
        <p>Loading…</p>
      ) : products.length === 0 ? (
        <p>No products yet. Create or import some to get started.</p>
      ) : (
        <ul className="products-grid">
          {products.map((product) => (
            <li key={product.id}>
              <Link to={`/product/${product.id}`} className="product-card">
                {product.default_image && (
                  <div className="product-card-thumbnail">
                    <img
                      src={product.default_image.image_link}
                      alt={product.name}
                    />
                  </div>
                )}
                <div className="product-card-body">
                  <strong>{product.name}</strong>
                  <p>{product.description}</p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}

      {modalOpen && (
        <ProductModal onSave={handleSave} onClose={() => setModalOpen(false)} />
      )}
    </section>
  );
}

// ── BriefsSection ──────────────────────────────────────────────────────────

function BriefsSection() {
  const [briefs, setBriefs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [briefModalOpen, setBriefModalOpen] = useState(false);

  const loadBriefs = async () => {
    try {
      const res = await fetch("/briefs");
      setBriefs(await res.json());
    } catch {
      alert("Error loading briefs.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBriefs();
  }, []);

  return (
    <section>
      <div className="section-header">
        <h2>Campaign Briefs</h2>
        <div className="header-actions">
          <JsonUploadButton
            endpoint="/briefs"
            onSuccess={loadBriefs}
            label="Upload JSON"
          />
          <button
            className="btn-primary"
            onClick={() => setBriefModalOpen(true)}
          >
            + New Brief
          </button>
        </div>
      </div>

      {loading ? (
        <p>Loading…</p>
      ) : briefs.length === 0 ? (
        <p>No briefs yet. Click "+ New Brief" to get started.</p>
      ) : (
        <ul className="briefs-list">
          {briefs.map((brief) => {
            const productCount =
              brief.products?.length ?? brief.product_ids?.length ?? 0;
            return (
              <li key={brief.id}>
                <Link to={`/brief/${brief.id}`} className="brief-card">
                  <div className="brief-card-header">
                    <span className="brief-card-id">{brief.name}</span>
                    <span className="brief-card-region">
                      {brief.target_region_market}
                    </span>
                  </div>
                  <p className="brief-card-message">
                    "{brief.campaign_message}"
                  </p>
                  <div className="brief-card-footer">
                    <span>{brief.target_audience}</span>
                    <span>
                      {productCount} product{productCount !== 1 ? "s" : ""}
                    </span>
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      )}

      {briefModalOpen && (
        <BriefModal
          onClose={() => setBriefModalOpen(false)}
          onSaved={loadBriefs}
        />
      )}
    </section>
  );
}

// ── ProductDetailPage ──────────────────────────────────────────────────────

function ProductDetailPage() {
  const { id } = useParams();
  const [product, setProduct] = useState(null);
  const [error, setError] = useState(null);
  const { previewUrl, fileInputRef, handleFileChange, clearPreview } =
    useImagePreview();
  const [uploading, setUploading] = useState(false);
  const [generating, setGenerating] = useState(false);

  const loadProduct = async () => {
    try {
      const r = await fetch(`/products/${id}`);
      if (!r.ok) throw new Error("Product not found.");
      setProduct(await r.json());
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadProduct();
  }, [id]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await fetch(`/products/${id}/generate_image`, {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok) {
        alert("Error: " + (data.error || "Unknown error."));
        return;
      }
      await loadProduct();
    } catch {
      alert("There was an error generating the image.");
    } finally {
      setGenerating(false);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    const file = fileInputRef.current?.files[0];
    if (!file) return;

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("image", file);

      const res = await fetch(`/products/${id}/default_image`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (res.ok) {
        clearPreview();
        await loadProduct();
      } else {
        alert("Error: " + (data.error || "Unknown error."));
      }
    } catch {
      alert("There was an error uploading the image.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <PageLoader loading={!product} error={error}>
      {() => (
        <main className="page">
          <Link to="/" className="back-link">
            ← Back to Home
          </Link>
          <h1>{product.name}</h1>

          <div className="detail-section">
            <div className="detail-field">
              <span className="detail-label">Description</span>
              <span className="detail-value">{product.description}</span>
            </div>
          </div>

          <div className="section-header" style={{ marginTop: "1.5em" }}>
            <h2 style={{ margin: 0 }}>Default Image</h2>
            <button
              className="btn-secondary"
              onClick={handleGenerate}
              disabled={generating || uploading}
            >
              {generating ? "Generating…" : "✨ Auto-generate Image"}
            </button>
          </div>
          {product.default_image ? (
            <div className="product-image-current">
              <img src={product.default_image.image_link} alt={product.name} />
            </div>
          ) : (
            <p className="hint">No default image set yet.</p>
          )}

          <form className="image-upload-form" onSubmit={handleUpload}>
            <h3>{product.default_image ? "Replace Image" : "Upload Image"}</h3>

            {previewUrl && (
              <div className="product-image-preview">
                <img src={previewUrl} alt="Preview" />
              </div>
            )}

            <div className="form-group">
              <label htmlFor="product-image-file">
                Image File
                <span className="field-hint"> — png, jpg, gif, webp</span>
              </label>
              <input
                id="product-image-file"
                type="file"
                accept="image/png,image/jpeg,image/gif,image/webp"
                ref={fileInputRef}
                onChange={handleFileChange}
                required
              />
            </div>

            <button type="submit" className="btn-primary" disabled={uploading}>
              {uploading
                ? "Uploading…"
                : product.default_image
                  ? "Replace Image"
                  : "Upload Image"}
            </button>
          </form>
        </main>
      )}
    </PageLoader>
  );
}

// ── Pages ──────────────────────────────────────────────────────────────────

function HomePage() {
  return (
    <main className="page">
      <ProductsSection />
      <hr />
      <BriefsSection />
    </main>
  );
}

function BriefDetailPage() {
  const { id } = useParams();
  const [brief, setBrief] = useState(null);
  const [error, setError] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [generatingProductId, setGeneratingProductId] = useState(null);
  const [generateStatus, setGenerateStatus] = useState("");

  const loadBrief = async () => {
    try {
      const r = await fetch(`/briefs/${id}`);
      if (!r.ok) throw new Error("Brief not found.");
      setBrief(await r.json());
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadBrief();
  }, [id]);

  const handleGenerateSingle = async (productId, productName) => {
    setGeneratingProductId(productId);
    setGenerateStatus(`Generating image for "${productName}"…`);
    try {
      const res = await fetch(
        `/briefs/${id}/products/${productId}/generate_localized_image`,
        { method: "POST" },
      );
      const data = await res.json();
      if (!res.ok) {
        alert("Error: " + (data.error || "Unknown error."));
        return;
      }
      await loadBrief();
    } catch {
      alert("There was an error generating the image.");
    } finally {
      setGeneratingProductId(null);
      setGenerateStatus("");
    }
  };

  const handleGenerateMissing = async () => {
    setGenerating(true);
    setGenerateStatus("Generating images…");
    try {
      const res = await fetch(
        `/briefs/${id}/generate_missing_localized_images`,
        { method: "POST" },
      );
      const data = await res.json();
      if (!res.ok) {
        alert("Error: " + (data.error || "Unknown error."));
        return;
      }
      await loadBrief();
      if (data.failed > 0) {
        alert(
          `Finished: ${data.generated} generated, ${data.failed} failed, ${data.skipped} already had images.`,
        );
      }
    } catch {
      alert("There was an error generating images.");
    } finally {
      setGenerating(false);
      setGenerateStatus("");
    }
  };

  return (
    <PageLoader loading={!brief} error={error}>
      {() => (
        <main className="page">
          <Link to="/" className="back-link">
            ← Back to Home
          </Link>
          <h1>{brief.name}</h1>

          <div className="detail-section">
            <div className="detail-field">
              <span className="detail-label">Region</span>
              <span className="detail-value">{brief.target_region_market}</span>
            </div>
            <div className="detail-field">
              <span className="detail-label">Audience</span>
              <span className="detail-value">{brief.target_audience}</span>
            </div>
            <div className="detail-field">
              <span className="detail-label">Message</span>
              <span className="detail-value">{brief.campaign_message}</span>
            </div>
          </div>

          <h2>Products</h2>
          {generateStatus && (
            <p className="hint" style={{ marginBottom: "0.75em" }}>
              {generateStatus}
            </p>
          )}
          {brief.products && brief.products.length > 0 ? (
            <ul className="products-list">
              {brief.products.map((product) => (
                <li key={product.id} className="product-item">
                  <div className="product-item-header">
                    {product.default_image ? (
                      <img
                        className="product-checklist-icon"
                        src={product.default_image.image_link}
                        alt={product.name}
                      />
                    ) : (
                      <span className="product-checklist-icon product-checklist-icon--empty" />
                    )}
                    <strong>{product.name}</strong>
                    <button
                      className="btn-secondary btn-sm"
                      onClick={() =>
                        handleGenerateSingle(product.id, product.name)
                      }
                      disabled={
                        generating ||
                        generatingProductId !== null ||
                        !product.default_image
                      }
                      title={
                        !product.default_image
                          ? "No default image — generate or upload one first"
                          : ""
                      }
                    >
                      {generatingProductId === product.id
                        ? "Generating…"
                        : brief.localized_images?.some(
                              (img) => img.product_id === product.id,
                            )
                          ? "✨ Regenerate Campaign Image"
                          : "✨ Generate Campaign Image"}
                    </button>
                  </div>
                  <p>{product.description}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="hint">No products linked to this brief.</p>
          )}

          <div className="section-header" style={{ marginTop: "2em" }}>
            <h2 style={{ margin: 0 }}>Campaign Images</h2>
            <button
              className="btn-secondary"
              onClick={handleGenerateMissing}
              disabled={
                generating || !brief.products || brief.products.length === 0
              }
            >
              {generating ? "Generating…" : "✨ Auto-generate Missing"}
            </button>
          </div>
          {brief.localized_images && brief.localized_images.length > 0 ? (
            <ul className="localized-images-gallery">
              {brief.localized_images.map((image) => {
                const product = brief.products?.find(
                  (p) => p.id === image.product_id,
                );
                return (
                  <li key={image.id} className="localized-image-card">
                    {image.generation_prompt && (
                      <div className="localized-image-prompt-overlay">
                        <p className="localized-image-prompt-text">
                          {image.generation_prompt}
                        </p>
                      </div>
                    )}
                    <div className="localized-image-caption">
                      <strong>{product?.name || image.product_id}</strong>
                      <span>{image.target_region_market}</span>
                      <span>{image.target_audience}</span>
                    </div>
                    <div className="localized-image-variants">
                      <div className="localized-image-variant">
                        <img
                          src={image.image_link}
                          alt={`${product?.name || image.product_id} — Square`}
                          className="variant-square"
                        />
                        <span className="variant-label">Square</span>
                      </div>
                      <div className="localized-image-variant">
                        <img
                          src={image.image_link_landscape}
                          alt={`${product?.name || image.product_id} — Landscape`}
                          className="variant-landscape"
                        />
                        <span className="variant-label">Landscape</span>
                      </div>
                      <div className="localized-image-variant">
                        <img
                          src={image.image_link_portrait}
                          alt={`${product?.name || image.product_id} — Portrait`}
                          className="variant-portrait"
                        />
                        <span className="variant-label">Portrait</span>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="hint">
              No campaign images yet. Click "✨ Auto-generate Missing" to create
              them.
            </p>
          )}
        </main>
      )}
    </PageLoader>
  );
}

// ── App ────────────────────────────────────────────────────────────────────

function App() {
  return (
    <div className="App">
      <Nav />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/product/:id" element={<ProductDetailPage />} />
        <Route path="/brief/:id" element={<BriefDetailPage />} />
      </Routes>
    </div>
  );
}

export default App;
