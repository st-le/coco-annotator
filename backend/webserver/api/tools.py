import os
import tempfile
from flask import Blueprint, request, jsonify
from pycocotools.coco import COCO
# from authentication import login_required
from flask_login import login_required

tools_blueprint = Blueprint('tools', __name__)

@login_required
@tools_blueprint.route('/statistics', methods=['POST'])
def get_statistics_from_coco_file():
    """
    Calculates statistics directly from an uploaded COCO JSON file
    without importing it into the database.
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected for uploading'}), 400

    if file and file.filename.endswith('.json'):
        temp_path = None
        try:
            # pycocotools loads from a file path, so we save to a temporary file
            with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix=".json", encoding='utf-8') as temp:
                file.seek(0)
                temp.write(file.read().decode('utf-8'))
                temp_path = temp.name
            
            coco = COCO(temp_path)

            # Calculate statistics
            annotated_image_ids = set(ann['image_id'] for ann in coco.anns.values())

            stats = {
                "total": {
                    "images": len(coco.getImgIds()),
                    "annotated_images": len(annotated_image_ids),
                    "annotations": len(coco.anns),
                    "categories": len(coco.getCatIds()),
                },
                "annotations_per_category": {
                    cat['name']: len(coco.getAnnIds(catIds=[cat['id']]))
                    for cat in coco.cats.values()
                },
                "annotated_images_per_category": {
                    cat['name']: len(coco.getImgIds(catIds=[cat['id']]))
                    for cat in coco.cats.values()
                }
            }

            return jsonify(stats)

        except Exception as e:
            return jsonify({'error': f'Error processing COCO file: {str(e)}'}), 500
        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
    else:
        return jsonify({'error': 'Invalid file format. Please upload a .json file'}), 400
