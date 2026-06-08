# import os
# import logging
# from src.core.parsers.base import BaseParser
#
# logger = logging.getLogger(__name__)
#
# try:
#     import aspose.tasks as tasks
# except ImportError:
#     tasks = None
#
#
# class MppParser(BaseParser):
#     def supports(self, extension: str) -> bool:
#         return extension.lower() == ".mpp"
#
#     def parse(self, file_path: str) -> str:
#         if tasks is None:
#             return f"Error: aspose-tasks not installed. Cannot parse {file_path}"
#
#         markdown_lines = []
#         file_name = os.path.basename(file_path)
#         markdown_lines.append(f"# MS Project Document: {file_name}")
#
#         try:
#             # Загрузка проекта
#             project = tasks.Project(file_path)
#
#             # Извлекаем общую информацию о проекте
#             proj_name = project.get(tasks.Prj.NAME) or file_name
#             markdown_lines.append(f"**Project Title:** {proj_name}")
#             markdown_lines.append("\n## Gantt Chart / Task List\n")
#
#             all_tasks = project.root_task.select_all_child_tasks()
#
#             for task in all_tasks:
#                 # Пропускаем пустые задачи
#                 if not task.get(tasks.Tsk.NAME):
#                     continue
#
#                 # Иерархия (WBS)
#                 level = task.get(tasks.Tsk.OUTLINE_LEVEL)
#                 indent = "  " * (level - 1)
#
#                 # Основные данные задачи
#                 name = task.get(tasks.Tsk.NAME)
#                 start = task.get(tasks.Tsk.START).strftime("%Y-%m-%d")
#                 finish = task.get(tasks.Tsk.FINISH).strftime("%Y-%m-%d")
#                 percent = task.get(tasks.Tsk.PERCENT_COMPLETE)
#
#                 # Длительность (красиво форматируем)
#                 duration = task.get(tasks.Tsk.DURATION)
#
#                 # Ресурсы
#                 resources = []
#                 for assignment in task.assignments:
#                     res = assignment.get(tasks.Asn.RESOURCE)
#                     if res and res.get(tasks.Rsc.NAME):
#                         resources.append(res.get(tasks.Rsc.NAME))
#
#                 res_str = f" [Assignees: {', '.join(resources)}]" if resources else ""
#
#                 # Формируем строку в Markdown
#                 # Используем уровень заголовка или список в зависимости от вложенности
#                 markdown_lines.append(
#                     f"{indent}- **{name}** | Start: {start} | End: {finish} | "
#                     f"Progress: {percent}% | Dur: {duration}{res_str}"
#                 )
#
#         except Exception as e:
#             logger.error(f"Failed to parse MPP {file_path}: {e}")
#             return f"Error parsing MS Project file: {str(e)}"
#
#         return "\n".join(markdown_lines)