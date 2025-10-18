# Contributing to Kite Connect to InfluxDB Data Fetcher

Thank you for your interest in contributing to this project! This document provides guidelines for contributing to the Kite Connect to InfluxDB Data Fetcher.

## 🚀 Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/your-username/datatoinfluxdb.git`
3. Create a new branch: `git checkout -b feature/your-feature-name`
4. Install dependencies: `pip install -r requirements.txt`

## 📝 Development Setup

### Prerequisites
- Python 3.8+
- InfluxDB 2.0+
- Kite Connect API credentials

### Setup
1. Copy `.sample.env` to `.env`
2. Fill in your API credentials in `.env`
3. Run `python auth.py` to authenticate with Kite Connect
4. Add stock symbols to `stocks.txt`

## 🔧 Making Changes

### Code Style
- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Add docstrings to functions and classes
- Keep functions focused and small

### Testing
- Test your changes with sample data
- Ensure both sync and async versions work
- Test error handling scenarios

### Documentation
- Update README.md if adding new features
- Add comments for complex logic
- Update docstrings for new functions

## 📋 Pull Request Process

1. **Create a feature branch** from `main`
2. **Make your changes** following the guidelines above
3. **Test your changes** thoroughly
4. **Update documentation** if needed
5. **Submit a pull request** with a clear description

### Pull Request Template
```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Performance improvement

## Testing
- [ ] Tested with sample data
- [ ] Both sync and async versions tested
- [ ] Error scenarios tested

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No sensitive data in commits
```

## 🐛 Reporting Issues

When reporting issues, please include:

1. **Environment details**:
   - Python version
   - Operating system
   - InfluxDB version

2. **Steps to reproduce**:
   - Clear steps to reproduce the issue
   - Expected vs actual behavior

3. **Error messages**:
   - Full error traceback
   - Log files if available

4. **Configuration**:
   - `.env` file structure (without sensitive values)
   - Stock symbols being used

## 💡 Feature Requests

When suggesting new features:

1. **Check existing issues** first
2. **Describe the use case** clearly
3. **Explain the benefits** to users
4. **Consider implementation complexity**

## 🔒 Security

- **Never commit sensitive data** (API keys, tokens, passwords)
- **Use environment variables** for configuration
- **Test with sample data** only
- **Report security issues** privately

## 📚 Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Follow the golden rule

## 🎯 Areas for Contribution

- **Performance improvements**
- **Additional data sources**
- **Better error handling**
- **Documentation improvements**
- **Testing coverage**
- **Docker improvements**
- **Grafana dashboards**

## 📞 Getting Help

- **GitHub Issues**: For bugs and feature requests
- **Discussions**: For questions and ideas
- **Documentation**: Check README.md first

## 🙏 Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes
- GitHub contributors page

Thank you for contributing to this project! 🚀
