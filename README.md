# Package Wizard

**Package Wizard** is a modern, user-friendly graphical tool for installing `.deb` packages on Linux. Designed to make package management effortless and visually appealing, Package Wizard guides users through the process of discovering, reviewing, and installing software packages with ease.

## Features

- **Intuitive Wizard Interface:** Step-by-step installation process with clear instructions and progress indicators.
- **Automatic Package Discovery:** Scans and lists all `.deb` packages in your archive for easy selection.
- **Dependency Handling:** Displays package dependencies and metadata before installation.
- **Custom Archive Support:** Supports extracting and installing packages from `.xdeb` and `.tar.gz` archives.
- **Dark/Light Mode Friendly:** Adapts to your system theme for a seamless experience.
- **Secure Installation:** Uses `pkexec` for privileged operations, ensuring system security.
- **Detailed Logs:** View terminal output and installation logs directly in the interface.
- **Modern UI:** Clean, attractive design with support for custom icons, banners, and watermarks.

## Getting Started

### Prerequisites

- Linux system with Python 3.7+
- PySide6 (`pip install PySide6`)
- Required system tools: `dpkg-deb`, `apt`, `pkexec`
- (Optional) `zstandard` for `.zstd` compression support

### Installation

1. Clone this repository:
    ```bash
    git clone https://github.com/Merdekasoft/packagewizard.git
    cd packagewizard
    ```

2. Install Python dependencies:
    ```bash
    pip install PySide6 zstandard
    ```

3. Make the script executable:
    ```bash
    chmod +x packagewizard
    ```

4. Run Package Wizard:
    ```bash
    ./packagewizard <path_to_package.xdeb>
    ```

## Usage

- Launch the wizard with your `.xdeb` or `.tar.gz` archive.
- Follow the on-screen instructions to review package details and install selected packages.
- Administrator privileges are required for installation.

## Screenshots

![packagewizard](https://i.imgur.com/fzBzpNB.png)

## License

This project is licensed under the terms described in the `LICENSE` file.

## Credits

- Developed by Merdekasoft and contributors.
- Uses [PySide6](https://wiki.qt.io/Qt_for_Python) for the graphical interface.
