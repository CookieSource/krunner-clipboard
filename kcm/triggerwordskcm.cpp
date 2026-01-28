#include <KCModule>
#include <KConfigGroup>
#include <KLocalizedString>
#include <KPluginFactory>
#include <KSharedConfig>

#include <QLabel>
#include <QLineEdit>
#include <QRegularExpression>
#include <QVBoxLayout>

#ifndef RUNNER_ID
#define RUNNER_ID "subnetting"
#endif

#ifndef DEFAULT_TRIGGER
#define DEFAULT_TRIGGER "subnet"
#endif

#ifndef PLUGIN_JSON
#define PLUGIN_JSON "kcm_krunner_triggerwords.json"
#endif

class TriggerWordsKcm : public KCModule
{
    Q_OBJECT

public:
    explicit TriggerWordsKcm(QObject *parent, const KPluginMetaData &metaData)
        : KCModule(parent, metaData)
    {
        auto *layout = new QVBoxLayout(widget());
        layout->setContentsMargins(0, 0, 0, 0);

        auto *label = new QLabel(i18n("Trigger words"), widget());
        layout->addWidget(label);

        m_lineEdit = new QLineEdit(widget());
        m_lineEdit->setPlaceholderText(i18n("Example: %1", QString::fromLatin1(DEFAULT_TRIGGER)));
        label->setBuddy(m_lineEdit);
        layout->addWidget(m_lineEdit);

        auto *hint = new QLabel(i18n("Separate multiple trigger words with spaces or commas."), widget());
        hint->setWordWrap(true);
        layout->addWidget(hint);

        connect(m_lineEdit, &QLineEdit::textChanged, this, [this]() {
            setNeedsSave(true);
        });
    }

    void load() override
    {
        const auto config = KSharedConfig::openConfig(QStringLiteral("krunnerrc"));
        KConfigGroup runnersGroup(config, QStringLiteral("Runners"));
        KConfigGroup runnerGroup(&runnersGroup, QStringLiteral(RUNNER_ID));

        const QStringList triggers = runnerGroup.readEntry(QStringLiteral("TriggerWords"), QStringList());
        const QStringList fallback = QStringList{QString::fromLatin1(DEFAULT_TRIGGER)};
        m_lineEdit->setText((triggers.isEmpty() ? fallback : triggers).join(QLatin1Char(' ')));

        setNeedsSave(false);
        KCModule::load();
    }

    void save() override
    {
        const auto config = KSharedConfig::openConfig(QStringLiteral("krunnerrc"));
        KConfigGroup runnersGroup(config, QStringLiteral("Runners"));
        KConfigGroup runnerGroup(&runnersGroup, QStringLiteral(RUNNER_ID));

        const QStringList triggers = splitTriggers(m_lineEdit->text());
        if (triggers.isEmpty()) {
            runnerGroup.deleteEntry(QStringLiteral("TriggerWords"));
        } else {
            runnerGroup.writeEntry(QStringLiteral("TriggerWords"), triggers);
        }
        runnerGroup.sync();
        config->sync();

        setNeedsSave(false);
        KCModule::save();
    }

    void defaults() override
    {
        m_lineEdit->setText(QString::fromLatin1(DEFAULT_TRIGGER));
        setNeedsSave(true);
        KCModule::defaults();
    }

private:
    static QStringList splitTriggers(const QString &text)
    {
        const QString trimmed = text.trimmed();
        if (trimmed.isEmpty()) {
            return {};
        }

        const QRegularExpression splitter(QStringLiteral("[,;\\s]+"));
        QStringList parts = trimmed.split(splitter, Qt::SkipEmptyParts);
        for (QString &part : parts) {
            part = part.trimmed();
        }
        parts.removeAll(QString());
        return parts;
    }

    QLineEdit *m_lineEdit = nullptr;
};

K_PLUGIN_CLASS_WITH_JSON(TriggerWordsKcm, PLUGIN_JSON)

#include "triggerwordskcm.moc"
