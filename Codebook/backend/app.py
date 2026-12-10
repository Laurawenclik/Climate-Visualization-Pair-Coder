from flask import Flask, request, jsonify,render_template,send_from_directory, session, url_for
from flask_cors import CORS
import csv
import psycopg2
import os
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash
from datetime import timedelta
from functools import wraps
import hashlib



app = Flask(__name__)
CORS(app)


app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is missing.")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get(
        "COOKIE_SECURE", "false"
    ).lower() == "true"
)



BASE_STORAGE_DIR = os.environ.get(
    "STORAGE_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "storage")
)

SCIENTIFIC_IMAGES_DIR = os.path.join(
    BASE_STORAGE_DIR,
    "scientific_images"
)

MEDIA_DIR = os.path.join(BASE_STORAGE_DIR, "media")

MEDIA_SOURCES = {
    "bbc": {
        "csv": "bbc_images_dataviz_dedup.csv",
        "images": "bbc_images_dataviz_dedup",
    },
    "guardian": {
        "csv": "guardian_images_dataviz_dedup.csv",
        "images": "guardian_images_dataviz_dedup",
    },
    "nytimes": {
            "csv": "nytimes_images_dataviz_dedup.csv",
            "images": "nytimes_images_dataviz_dedup",
    },
}
os.makedirs(SCIENTIFIC_IMAGES_DIR, exist_ok=True)
def get_scientific_image_directory(coder_name):
    safe_coder_name = secure_filename(coder_name.replace(" ", "_"))

    if not safe_coder_name:
        raise ValueError("Invalid coder name.")

    image_dir = os.path.join(
        SCIENTIFIC_IMAGES_DIR,
        safe_coder_name
    )

    os.makedirs(image_dir, exist_ok=True)
    return image_dir

def get_scientific_image_filename(record_id, extension):
    safe_record_id = secure_filename(record_id)[:60]

    record_hash = hashlib.sha256(
        record_id.encode("utf-8")
    ).hexdigest()[:12]

    return f"{safe_record_id}_{record_hash}{extension}"

from flask import redirect, url_for
@app.route("/", methods=["GET"])
def index():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    return render_template("index.html")


@app.route("/login", methods=["GET"])
def login_page():
    if "user_id" in session:
        return redirect(url_for("index"))

    return render_template("login.html")



DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": os.environ.get("DB_PORT", "5432"),
    "dbname": os.environ.get("DB_NAME", "climate_visu"),
    "user": os.environ.get("DB_USER", "postgres"),
    "password": os.environ.get("DB_PASSWORD", "postgres"),
}


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required."}), 401
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required."}), 401

        if session.get("role") != "admin":
            return jsonify({"error": "Administrator access required."}), 403

        return f(*args, **kwargs)
    return decorated_function




def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


@app.route("/api/scientific-images", methods=["POST"])
@login_required
def upload_scientific_image():

    if "source_image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["source_image"]

    if not file.filename:
        return jsonify({"error": "No filename provided."}), 400

    coder_name = session.get("coder_name")
    record_id = request.form.get("record_id", "").strip()

    if not coder_name:
        return jsonify({"error": "No coder identity associated with this account."}), 403

    if not record_id:
        return jsonify({"error": "record_id is required."}), 400

    allowed_extensions = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".tif", ".tiff"}

    original_filename = secure_filename(file.filename)
    extension = os.path.splitext(original_filename)[1].lower()

    if extension not in allowed_extensions:
        return jsonify({"error": "Unsupported image format."}), 400

    try:
        image_dir = get_scientific_image_directory(coder_name)

        filename = get_scientific_image_filename(record_id, extension)
        file_path = os.path.join(image_dir, filename)

        file.save(file_path)

        relative_path = os.path.relpath(file_path, BASE_STORAGE_DIR)

        return jsonify({
            "success": True,
            "filename": original_filename,
            "path": relative_path
        })

    except Exception as error:
        print("Error while uploading scientific image:", error)
        return jsonify({"error": "Unable to save image."}), 500



@app.route("/api/scientific-images", methods=["GET"])
@login_required
def get_scientific_image():

    coder_name = session.get("coder_name")
    record_id = request.args.get("record_id", "").strip()

    if not coder_name:
        return jsonify({"error": "No coder identity associated with this account."}), 403

    if not record_id:
        return jsonify({"error": "record_id is required."}), 400

    try:
        image_dir = get_scientific_image_directory(coder_name)

        safe_record_id = secure_filename(record_id)[:60]

        record_hash = hashlib.sha256(
            record_id.encode("utf-8")
        ).hexdigest()[:12]

        filename_prefix = f"{safe_record_id}_{record_hash}."

        matching_files = [
            filename
            for filename in os.listdir(image_dir)
            if filename.startswith(filename_prefix)
        ]

        if not matching_files:
            return jsonify({"error": "Scientific image not found."}), 404

        return send_from_directory(image_dir, matching_files[0])

    except Exception as error:
        print("Error while retrieving scientific image:", error)
        return jsonify({"error": "Unable to retrieve image."}), 500


@app.route("/api/codings", methods=["GET"])
@login_required
def get_codings():

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if session.get("role") == "admin":
            coder_name = request.args.get("coder_name")
            if coder_name:
                cursor.execute(
                    """
                    SELECT * FROM public.result
                    WHERE coder_name = %s
                    ORDER BY coded_at
                    """,
                    (coder_name,)
                )
            else:
                cursor.execute(
                    """
                    SELECT * FROM public.result
                    ORDER BY coded_at
                    """
                )

        else:
            coder_name = session.get("coder_name")
            cursor.execute(
                """
                SELECT * FROM public.result
                WHERE coder_name = %s
                ORDER BY coded_at
                """,
                (coder_name,)
            )

        rows = cursor.fetchall()
        column_names = [description[0] for description in cursor.description]

        result = [dict(zip(column_names, row)) for row in rows]

        cursor.close()
        conn.close()

        return jsonify(result)

    except Exception as error:
        print("Error while loading codings:", error)
        return jsonify({"error": "Unable to load codings."}), 500



@app.route("/api/codings", methods=["POST"])
@login_required
def save_coding():

    record = request.get_json()

    if not record:
        return jsonify({"error": "No record provided."}), 400

    record_id = record.get("record_id")

    if not record_id:
        return jsonify({"error": "record_id is required."}), 400

    coder_name = session.get("coder_name")

    if session.get("role") != "admin" and not coder_name:
        return jsonify({"error": "No coder identity associated with this account."}), 403

    # Override any coder_name sent by the frontend
    record["coder_name"] = coder_name

    columns = [
        "record_id",
        "coder_name",
        "source_organization",
        "source_report_cycle",
        "source_working_group",
        "source_figure_id",
        "source_figure_url",
        "additional_sources",
        "media_outlet",
        "media_article_title",
        "media_article_url",
        "media_publication_date",
        "media_updated_date",
        "coding_confidence",
        "coder_notes",
        "source_image_filename",
        "source_image_export_path",
        "media_image_filename",
        "media_image_export_path",
        "media_csv_local_path",
        "media_csv_article_id",
        "media_csv_image_url",

        "data_variables_scope",
        "variables_data_added_count",
        "variables_data_removed_count",
        "variables_spatial_added_count",
        "variables_spatial_removed_count",
        "variables_temporal_added_count",
        "variables_temporal_removed_count",
        "spatial_scope",
        "spatial_scope_details",

        "temporal_scope",
        "temporal_scope_details",

        "data_aggregation_transformation",
        "data_aggregation_description",

        "uncertainty_visibility",
        "uncertainty_changed_type",
        "uncertainty_elements",
        "uncertainty_elements_other",

        "source_attribution_visibility",
        "source_attribution_type",

        "chart_type_relation",
        "chart_type_from",
        "chart_type_to",
        "chart_type_change_notes",

        "panel_count",
        "panel_count_source",
        "panel_count_media",

        "visual_density_change",
        "layout_reordering",

        "axes_scales",
        "axes_scales_description",

        "legend",
        "legend_description",

        "visual_emphasis",
        "visual_emphasis_description",

        "color_function",

        "visual_mapping",
        "visual_mapping_description",

        "annotations",
        "annotations_description",

        "external_notes_explanations",
        "external_notes_explanations_description",

        "decorations",
        "decorations_description",
        "color_palette",
        "color_palette_description",

        "title_word_count_change",
        "subtitle_word_count_change",

        "media_title_function",
        "scientific_title_function",
        "media_subtitle_function",
        "scientific_subtitle_function",

        "message_fidelity",
        "message_fidelity_description",

        "narrative_frame",
        "narrative_frame_other",

        "coded_at",
    ]
    values = [record.get(column, "") for column in columns]


    column_sql = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))

    update_columns = [column for column in columns if column not in ("record_id", "coder_name")]

    update_sql = ", ".join(f"{column} = EXCLUDED.{column}" for column in update_columns)

    sql = f"""
        INSERT INTO public.result ({column_sql})
        VALUES ({placeholders})
        ON CONFLICT (record_id, coder_name)
        DO UPDATE SET {update_sql}
    """

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(sql, values)
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"success": True,"record_id": record_id,"coder_name": coder_name})

    except Exception as error:
        print("Error while saving coding:", error)

        return jsonify({"success": False,"error": str(error)}), 500





@app.route("/api/status", methods=["GET"])
@login_required
def get_status():

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # cursor.execute(
        #     """
        #     SELECT
        #         row_key,
        #         disposition,
        #         source_unclear,
        #         completed_by,
        #         completed_at,
        #         record_id,
        #         updated_by,
        #         updated_at
        #     FROM public.status
        #     ORDER BY row_key
        #     """
        # )
        cursor.execute(
            """
            SELECT
                s.row_key,
                s.disposition,
                s.source_unclear,
                s.completed_by,
                s.completed_at,
                s.record_id,
                s.updated_by,
                s.updated_at,
                COALESCE(r.completed_by_list, ARRAY[]::text[]) AS completed_by_list
            FROM public.status s
            LEFT JOIN (
                SELECT
                    media_csv_local_path,
                    ARRAY_AGG(DISTINCT coder_name ORDER BY coder_name) AS completed_by_list
                FROM public.result
                WHERE media_csv_local_path IS NOT NULL
                AND TRIM(media_csv_local_path) <> ''
                AND coder_name IS NOT NULL
                AND TRIM(coder_name) <> ''
                GROUP BY media_csv_local_path
            ) r
                ON r.media_csv_local_path = (
                    SELECT media_csv_local_path
                    FROM public.result
                    WHERE record_id = s.record_id
                    LIMIT 1
                )
            ORDER BY s.row_key
            """
        )
        rows = cursor.fetchall()

        column_names = [description[0] for description in cursor.description]

        result = [dict(zip(column_names, row)) for row in rows]

        cursor.close()
        conn.close()

        return jsonify(result)

    except Exception as error:
        print("Error while loading status:", error)

        return jsonify({"error": str(error)}), 500

 
@app.route("/api/status", methods=["POST"])
@login_required
def save_status():

    status = request.get_json()

    if not status:
        return jsonify({"error": "No status provided."}), 400

    row_key = status.get("row_key")

    if not row_key:
        return jsonify({"error": "row_key is required."}), 400

    sql = """
        INSERT INTO public.status (
            row_key,
            disposition,
            source_unclear,
            completed_by,
            completed_at,
            record_id,
            updated_by,
            updated_at
        )
        VALUES (%s, %s, %s, %s,%s, %s, %s, %s)
        ON CONFLICT (row_key)
        DO UPDATE SET
            disposition = EXCLUDED.disposition,
            source_unclear = EXCLUDED.source_unclear,
            completed_by = EXCLUDED.completed_by,
            completed_at = EXCLUDED.completed_at,
            record_id = EXCLUDED.record_id,
            updated_by = EXCLUDED.updated_by,
            updated_at = EXCLUDED.updated_at
    """

    username = session.get("coder_name") or session.get("username")

    values = (
        row_key,
        status.get("disposition", ""),
        status.get("source_unclear", ""),
        username if status.get("disposition") == "completed" else "",
        status.get("completed_at", ""),
        status.get("record_id", ""),
        username,
        status.get("updated_at", ""),
    )
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(sql, values)

        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({"success": True,"row_key": row_key})

    except Exception as error:
        print("Error while saving status:", error)

        return jsonify({"success": False,"error": str(error)}), 500


@app.route("/api/codings", methods=["DELETE"])
@login_required
def delete_coding():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400
    record_id = data.get("record_id")
    if not record_id:
        return jsonify({"error": "record_id is required."}), 400
    coder_name = session.get("coder_name")

    if session.get("role") != "admin" and not coder_name:
        return jsonify({"error": "No coder identity associated with this account."}), 403

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM public.result WHERE record_id = %s AND coder_name = %s
            """,
            (record_id, coder_name)
        )

        deleted_count = cursor.rowcount

        if deleted_count == 0:
            conn.rollback()
            cursor.close()
            conn.close()
            return jsonify({"success": False,"error": "Coding not found."}), 404

        cursor.execute(
            """
            SELECT COUNT(*) FROM public.result WHERE record_id = %s
            """,
            (record_id,)
        )

        remaining_codings = cursor.fetchone()[0]

        if remaining_codings == 0:
            cursor.execute(
                """
                DELETE FROM public.status WHERE record_id = %s
                """,
                (record_id,)
            )

        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "record_id": record_id,
            "coder_name": coder_name,
            "remaining_codings": remaining_codings,
            "status_deleted": remaining_codings == 0
        })

    except Exception as error:
        print("Error while deleting coding:", error)

        try:
            conn.rollback()
            cursor.close()
            conn.close()
        except Exception:
            pass

        return jsonify({"success": False,"error": str(error)}), 500


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing login information."}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, username, password_hash, role, coder_name, is_active
            FROM public.app_users
            WHERE username = %s
            """,
            (username,)
        )

        user = cursor.fetchone()

        if (not user or not user[5] or not check_password_hash(user[2], password)
        ):
            return jsonify({
                "success": False,
                "error": "Invalid username or password."
            }), 401

        session.clear()
        session.permanent = False

        session["user_id"] = user[0]
        session["username"] = user[1]
        session["role"] = user[3]
        session["coder_name"] = user[4]

        return jsonify({
            "success": True,
            "user": {
                "username": user[1],
                "role": user[3],
                "coder_name": user[4]
            }
        })

    except Exception as error:
        print("Login error:", error)
        return jsonify({"error": "Unable to log in."}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/me", methods=["GET"])
def current_user():
    if "user_id" not in session:
        return jsonify({"authenticated": False})

    return jsonify({
        "authenticated": True,
        "user": {
            "username": session.get("username"),
            "role": session.get("role"),
            "coder_name": session.get("coder_name")
        }
    })



@app.route("/api/media/<source_group>", methods=["GET"])
@login_required
def load_media_csv(source_group):

    source = MEDIA_SOURCES.get(source_group.lower())

    if not source:
        return jsonify({"error": "Unknown media source."}), 404

    csv_path = os.path.join(
        MEDIA_DIR,
        source_group.lower(),
        source["csv"]
    )

    if not os.path.isfile(csv_path):
        return jsonify({"error": "Media CSV not found."}), 404

    try:
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            rows = list(reader)

        for row in rows:
            local_path = (row.get("local_image_path") or "").replace("\\", "/")
            filename = local_path.rsplit("/", 1)[-1]

            row["media_image_url"] = (
                url_for(
                    "serve_media_image",
                    source_group=source_group.lower(),
                    filename=filename
                )
                if filename else ""
            )

        return jsonify({
            "source": source_group.lower(),
            "count": len(rows),
            "rows": rows
        })

    except Exception as error:
        print("Error while loading media CSV:", error)
        return jsonify({"error": "Unable to load media CSV."}), 500

@app.route("/api/media/<source_group>/images/<path:filename>", methods=["GET"])
@login_required
def serve_media_image(source_group, filename):

    source = MEDIA_SOURCES.get(source_group.lower())

    if not source:
        return jsonify({"error": "Unknown media source."}), 404

    image_dir = os.path.join(
        MEDIA_DIR,
        source_group.lower(),
        source["images"]
    )

    return send_from_directory(image_dir, filename)

if __name__ == "__main__":
    app.run(host="127.0.0.1",port=5000,debug=True)