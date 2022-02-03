from argparse import ArgumentParser

import discourse_section_annotator_json
from code.util import io_util
from code.util import preprocess_util


def clean_annotated_paragraphs(input_path, output_path):
    discourse_annotation = io_util.read_json(input_path)

    for field in discourse_annotation[discourse_section_annotator_json.XML_TAG_FIELDS]:
        cleaned_par_text = clean_paragraph_text(field[discourse_section_annotator_json.XML_TAG_TEXT])
        field[discourse_section_annotator_json.XML_TAG_TEXT] = cleaned_par_text
    io_util.write_json(output_path, discourse_annotation)


def clean_paragraph_text(sentences):
    # 1. preprocess
    # a. clean non asci
    # cleaned_paragraph = preprocess_util.remove_non_ascii(raw_paragraph)
    for i in range(len(sentences)):
        # b. normalize abbreviations
        sentences[i] = preprocess_util.normalize_abbreviations(sentences[i])
        # c. remove hyphen
        sentences[i] = preprocess_util.remove_non_necessary_hyphen(sentences[i])
        # d. clean rejected regex
        sentences[i] = preprocess_util.remove_rejected_regex(sentences[i])

    # # 2. split sentences
    # sentences = preprocess_util.split_paragraph_sentences(cleaned_paragraph)

    # 3. post process sentences
    # a. remove non informative  sentences
    cleaned_sentences = preprocess_util.remove_non_informative_sentences(sentences)
    # b. merge uncomplete sentences
    cleaned_sentences = preprocess_util.merge_not_completed_sentences(cleaned_sentences)

    return cleaned_sentences


def main(args):
    input_path = args.input_path
    output_path = args.output_path

    clean_annotated_paragraphs(input_path, output_path)


if __name__ == "__main__":
    parser = ArgumentParser("Clean text generated from the process of discourse annotation.")
    parser.add_argument("input_path", help="The input path of the json output of discourse_sections.")
    parser.add_argument("output_path", help="The output path for text after cleaning.")

    args = parser.parse_args()

    main(args)
