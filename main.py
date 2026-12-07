import sys
import argparse
from translator import ConfigTranslator

def main():
    parser = argparse.ArgumentParser(description="Translator for educational config language to YAML")
    parser.add_argument("output_file", help="Path to output YAML file")
    args = parser.parse_args()

    # Чтение из stdin
    print("Введите текст конфигурации (Ctrl+D для завершения ввода):", file=sys.stderr)
    input_text = sys.stdin.read()

    translator = ConfigTranslator()
    try:
        yaml_output = translator.translate(input_text)
        
        # Запись в файл
        with open(args.output_file, 'w', encoding='utf-8') as f:
            f.write(yaml_output)
            
        print(f"Успешно преобразовано в {args.output_file}", file=sys.stderr)
        
    except Exception as e:
        print(f"Ошибка синтаксиса или выполнения: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()