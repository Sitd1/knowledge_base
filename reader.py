import asyncio
from pathlib import Path
from src.ingestion.extraction.document_extractor import DocumentExtractor

# # --- Применение ---
# file_path = "your_file.pdf"
# processed_data = get_structured_chunks(file_path)

# Вывод для проверки



async def file_to_md(file_path):
    print('process', file_path)

    with open(file_path, 'rb') as f:
        file_content = f.read()

    extractor = DocumentExtractor()
    result = await extractor.process_file(
        file_content=file_content,
        file_name=Path(file_path).name
    )
    text_content = result.content_markdown
    print('processed', file_path)
    return text_content

def write_to_md(text_content, new_file_path):
    with open(new_file_path, "w", encoding="utf-8") as file:
        file.write(text_content)
        print('saved', new_file_path)

def make_new_file_path(folder: Path, file_path: Path):
    # suffix = file_path.suffix
    file_name = file_path.name #.removesuffix(suffix)
    new_file_name = f'{file_name}.md'
    return folder / new_file_name



if __name__ == "__main__":
    folder_path = Path('/Users/dsitdikov001/Projects/Repositories/knowledge_base_pmo/data_example/file_to_md_cases')
    out_folder = Path('data_example/out_docling2')
    if not out_folder.exists():
        out_folder.mkdir(parents=True)
    # (PNG, TIFF, JPEG
    file_paths = folder_path.glob('*')

    exceptions = []
    error_files = []

    for file_path in file_paths:
        # if file_path.suffix not in [".vsdx"]:
        #     continue
        try:
            text_content = asyncio.run(file_to_md(file_path))
            new_file_path = make_new_file_path(out_folder, file_path)
            write_to_md(text_content, new_file_path)
        except Exception as e:
            exceptions.append(e)
            error_files.append(file_path)
            print(e)

    print('*' * 100)
    print('-' * 100)
    print('*' * 100)
    print('Error files:')
    print(error_files)

        # break
