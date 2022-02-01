import json
import os

import requests
from flask import Flask
from flask import request
from werkzeug.utils import secure_filename

from code.util import io_util

ALLOWED_EXTENSIONS = {'pdf'}

app = Flask(__name__)

CONFIG_PATH = "/config/config.json"

with open(CONFIG_PATH, "r") as fp:
    config = json.load(fp)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def upload_paper(working_dir, pdf_paper, paper_id):
    if pdf_paper and allowed_file(pdf_paper.filename):
        filename = secure_filename(str(paper_id) + ".pdf")
        if not io_util.path_exits(working_dir):
            io_util.mkdir(working_dir)
        pdf_paper.save(io_util.join(working_dir, filename))


def parse_paper(working_dir, paper_name, paper_id):
    parser_host = config['services_info']['pdf_parser']['host']
    parser_end_point = config['services_info']['pdf_parser']['end_point']
    #
    with open(io_util.join(working_dir, str(paper_id) + ".pdf"), "rb") as a_file:
        file_dict = {"input": a_file}
        response = requests.post(parser_host + parser_end_point, files=file_dict,
                                 data={'teiCoordinates': 1, "segmentSentences": 1})

    if response.status_code == 200:
        io_util.write_text_to_file(io_util.join(working_dir, str(paper_id) + ".tei.xml"), response.text)
        return True

    print(response.content)
    return False


def discourse_section_annotation(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'annotation/discourse_section_annotator_json.py') \
          + ' ' + str(paper_id) \
          + ' ' + io_util.join(working_dir, str(paper_id) + '.tei.xml') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.json')

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


def clean_discourse_section_annotation(working_dir, paper_id):
    cmd = "python " + io_util.join(config['app_data']['src_code_dir'], 'annotation/discourse_section_cleaner.py') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section.json') \
          + ' ' + io_util.join(working_dir, str(paper_id) + '_discourse_section_cleaned.json')

    print("Running the cmd:", cmd, "...")
    os.system(cmd)


@app.route('/identify_discourse_sections', methods=['POST'])
def identify_discourse_sections():
    pdf_paper = request.files['pdf_article']
    paper_id = request.form['paper_id']
    working_dir = io_util.join(config['app_data']['tmp_data_dir'], str(paper_id))

    # 1. upload the paper to the local
    upload_paper(working_dir, pdf_paper, paper_id)

    # 2. pdf parsing
    print("Parsing the pdf ... ")
    pdf_parsed = parse_paper(working_dir, pdf_paper.filename, paper_id)
    if not pdf_parsed:
        return 'Fail'

    # 3. discourse section annotation
    print("Annotating discourse sections ...")
    discourse_section_annotation(working_dir, paper_id)

    # 4. clean text
    print("preprocess text ..")
    clean_discourse_section_annotation(working_dir, paper_id)

    return io_util.read_json(io_util.join(working_dir, str(paper_id) + '_discourse_section_cleaned.json'))
