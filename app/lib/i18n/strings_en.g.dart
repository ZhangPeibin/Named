///
/// Generated file. Do not edit.
///
// coverage:ignore-file
// ignore_for_file: type=lint, unused_import
// dart format off

part of 'strings.g.dart';

// Path: <root>
typedef TranslationsEn = Translations; // ignore: unused_element
class Translations with BaseTranslations<AppLocale, Translations> {
	/// Returns the current translations of the given [context].
	///
	/// Usage:
	/// final t = Translations.of(context);
	static Translations of(BuildContext context) => InheritedLocaleData.of<AppLocale, Translations>(context).translations;

	/// You can call this constructor and build your own translation instance of this locale.
	/// Constructing via the enum [AppLocale.build] is preferred.
	Translations({Map<String, Node>? overrides, PluralResolver? cardinalResolver, PluralResolver? ordinalResolver, TranslationMetadata<AppLocale, Translations>? meta})
		: assert(overrides == null, 'Set "translation_overrides: true" in order to enable this feature.'),
		  $meta = meta ?? TranslationMetadata(
		    locale: AppLocale.en,
		    overrides: overrides ?? {},
		    cardinalResolver: cardinalResolver,
		    ordinalResolver: ordinalResolver,
		  ) {
		$meta.setFlatMapFunction(_flatMapFunction);
	}

	/// Metadata for the translations of <en>.
	@override final TranslationMetadata<AppLocale, Translations> $meta;

	/// Access flat map
	dynamic operator[](String key) => $meta.getTranslation(key);

	late final Translations _root = this; // ignore: unused_field

	Translations $copyWith({TranslationMetadata<AppLocale, Translations>? meta}) => Translations(meta: meta ?? this.$meta);

	// Translations
	late final Translations$app$en app = Translations$app$en._(_root);
	late final Translations$common$en common = Translations$common$en._(_root);
	late final Translations$notFound$en notFound = Translations$notFound$en._(_root);
	late final Translations$error$en error = Translations$error$en._(_root);
	late final Translations$todoDemo$en todoDemo = Translations$todoDemo$en._(_root);
	late final Translations$settings$en settings = Translations$settings$en._(_root);
	late final Translations$auth$en auth = Translations$auth$en._(_root);
	late final Translations$appUpdate$en appUpdate = Translations$appUpdate$en._(_root);
	late final Translations$webView$en webView = Translations$webView$en._(_root);
	late final Translations$photo$en photo = Translations$photo$en._(_root);
	late final Translations$readme$en readme = Translations$readme$en._(_root);
	late final Translations$soul$en soul = Translations$soul$en._(_root);
	late final Translations$companion$en companion = Translations$companion$en._(_root);
	late final Translations$navigation$en navigation = Translations$navigation$en._(_root);
	late final Translations$write$en write = Translations$write$en._(_root);
	late final Translations$understand$en understand = Translations$understand$en._(_root);
	late final Translations$talk$en talk = Translations$talk$en._(_root);
	late final Translations$timeline$en timeline = Translations$timeline$en._(_root);
	late final Translations$practice$en practice = Translations$practice$en._(_root);
	late final Translations$talks$en talks = Translations$talks$en._(_root);
	late final Translations$reads$en reads = Translations$reads$en._(_root);
	late final Translations$words$en words = Translations$words$en._(_root);
	late final Translations$history$en history = Translations$history$en._(_root);
	late final Translations$challenge$en challenge = Translations$challenge$en._(_root);
	late final Translations$daily$en daily = Translations$daily$en._(_root);
	late final Translations$ask$en ask = Translations$ask$en._(_root);
}

// Path: app
class Translations$app$en {
	Translations$app$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Named'
	String get name => 'Named';

	/// en: 'Open API demo'
	String get openApiDemo => 'Open API demo';

	/// en: 'Language'
	String get languageSettings => 'Language';
}

// Path: common
class Translations$common$en {
	Translations$common$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Couldn't load. Please try again.'
	String get loadFailed => 'Couldn\'t load. Please try again.';

	/// en: 'Retry'
	String get retry => 'Retry';

	/// en: 'Something went wrong'
	String get somethingWentWrong => 'Something went wrong';

	/// en: 'Please try again.'
	String get pleaseTryAgain => 'Please try again.';

	/// en: 'No data here'
	String get noDataHere => 'No data here';

	/// en: 'Try again'
	String get tryAgain => 'Try again';

	/// en: 'Environment'
	String get environment => 'Environment';

	/// en: 'API Base URL'
	String get apiBaseUrl => 'API Base URL';

	/// en: 'Send code'
	String get sendCode => 'Send code';

	/// en: 'Sending...'
	String get sendingCode => 'Sending...';

	/// en: 'Confirm'
	String get confirm => 'Confirm';

	/// en: 'Cancel'
	String get cancel => 'Cancel';

	/// en: 'Close'
	String get close => 'Close';

	/// en: 'Coming next.'
	String get comingSoon => 'Coming next.';
}

// Path: notFound
class Translations$notFound$en {
	Translations$notFound$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Page not found'
	String get title => 'Page not found';

	/// en: 'The page you requested does not exist.'
	String get description => 'The page you requested does not exist.';

	/// en: 'No route matches ${location}.'
	String noRoute({required Object location}) => 'No route matches ${location}.';
}

// Path: error
class Translations$error$en {
	Translations$error$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Something went wrong. Please try again.'
	String get unknown => 'Something went wrong. Please try again.';

	/// en: 'Network connection failed. Please check your connection and try again.'
	String get network => 'Network connection failed. Please check your connection and try again.';

	/// en: 'Request timed out. Please try again.'
	String get timeout => 'Request timed out. Please try again.';

	/// en: 'Request was cancelled.'
	String get cancelled => 'Request was cancelled.';

	/// en: 'Invalid request. Please check your input.'
	String get badRequest => 'Invalid request. Please check your input.';

	/// en: 'Server error. Please try again later.'
	String get serverError => 'Server error. Please try again later.';

	/// en: 'Session expired. Please sign in again.'
	String get unauthorized => 'Session expired. Please sign in again.';
}

// Path: todoDemo
class Translations$todoDemo$en {
	Translations$todoDemo$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Todo Demo'
	String get title => 'Todo Demo';

	/// en: 'Loading todo...'
	String get loading => 'Loading todo...';

	/// en: 'yes'
	String get completedYes => 'yes';

	/// en: 'no'
	String get completedNo => 'no';

	/// en: 'Completed: ${value}'
	String completedLabel({required Object value}) => 'Completed: ${value}';

	/// en: 'Todo #${id}'
	String todoNumber({required Object id}) => 'Todo #${id}';

	/// en: 'Failed to load todo'
	String get loadFailed => 'Failed to load todo';

	/// en: 'USE_MOCK_API is on — empty/error scenarios run locally.'
	String get mockEnabled => 'USE_MOCK_API is on — empty/error scenarios run locally.';

	/// en: 'USE_MOCK_API is off — success uses the remote API; empty/error still use local mock.'
	String get mockDisabled => 'USE_MOCK_API is off — success uses the remote API; empty/error still use local mock.';

	/// en: 'Success'
	String get scenarioSuccess => 'Success';

	/// en: 'Empty'
	String get scenarioEmpty => 'Empty';

	/// en: 'Error'
	String get scenarioError => 'Error';

	/// en: 'No todo'
	String get emptyTitle => 'No todo';

	/// en: 'This is the empty state for the API demo.'
	String get emptyMessage => 'This is the empty state for the API demo.';
}

// Path: settings
class Translations$settings$en {
	Translations$settings$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Settings'
	String get title => 'Settings';

	/// en: 'Language'
	String get language => 'Language';

	/// en: 'Theme'
	String get theme => 'Theme';

	/// en: 'Theme'
	String get themeTitle => 'Theme';

	/// en: 'Ink & Cobalt'
	String get themeCobalt => 'Ink & Cobalt';

	/// en: 'Clean and modern'
	String get themeCobaltDescription => 'Clean and modern';

	/// en: 'Ink & Parchment'
	String get themeParchment => 'Ink & Parchment';

	/// en: 'Warm and editorial'
	String get themeParchmentDescription => 'Warm and editorial';

	/// en: 'Plum & Sand'
	String get themePlum => 'Plum & Sand';

	/// en: 'Distinctive and warm'
	String get themePlumDescription => 'Distinctive and warm';

	/// en: 'Ink & Linen'
	String get themeSky => 'Ink & Linen';

	/// en: 'Calm and bright'
	String get themeSkyDescription => 'Calm and bright';

	/// en: 'Default'
	String get defaultLabel => 'Default';

	/// en: 'Sign out'
	String get signOut => 'Sign out';

	/// en: 'Language'
	String get languageTitle => 'Language';

	/// en: 'English'
	String get english => 'English';

	/// en: 'Chinese'
	String get chinese => 'Chinese';

	/// en: 'Daily reminder'
	String get reminder => 'Daily reminder';

	/// en: 'A quiet nudge when your story is ready.'
	String get reminderHint => 'A quiet nudge when your story is ready.';

	/// en: 'Reminder time'
	String get reminderTime => 'Reminder time';

	/// en: 'Notifications are disabled. Allow them in system settings.'
	String get notificationsDenied => 'Notifications are disabled. Allow them in system settings.';
}

// Path: auth
class Translations$auth$en {
	Translations$auth$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Sign in'
	String get signInTitle => 'Sign in';

	/// en: 'Dev Sign In'
	String get devSignIn => 'Dev Sign In';

	/// en: 'Writes a fake token so you can verify the auth session skeleton locally.'
	String get devSignInHint => 'Writes a fake token so you can verify the auth session skeleton locally.';

	/// en: 'Sign out'
	String get signOut => 'Sign out';

	/// en: 'Choose the language you want explanations in. You can change it later.'
	String get nativeLanguageIntro => 'Choose the language you want explanations in. You can change it later.';

	/// en: 'Sign in with your email. We will send a 6-digit code.'
	String get emailIntro => 'Sign in with your email. We will send a 6-digit code.';

	/// en: 'Native language'
	String get nativeLanguage => 'Native language';

	/// en: 'e.g. zh, en, es'
	String get nativeLanguageHint => 'e.g. zh, en, es';

	/// en: 'Continue'
	String get continueLabel => 'Continue';

	/// en: 'I already have an account'
	String get alreadyHaveAccount => 'I already have an account';

	/// en: 'Email'
	String get email => 'Email';

	/// en: 'you@example.com'
	String get emailHint => 'you@example.com';

	/// en: 'Verification code'
	String get code => 'Verification code';

	/// en: 'Code sent to {email}'
	String get codeSentTo => 'Code sent to {email}';

	/// en: 'Verify'
	String get verify => 'Verify';

	/// en: 'Verifying...'
	String get verifying => 'Verifying...';

	/// en: 'Back'
	String get back => 'Back';

	/// en: 'Enter a valid email.'
	String get invalidEmail => 'Enter a valid email.';

	/// en: 'Enter the 6-digit code.'
	String get invalidCode => 'Enter the 6-digit code.';

	/// en: 'Choose your native language.'
	String get nativeLanguageRequired => 'Choose your native language.';

	/// en: 'YOUR EVERYDAY, IN ENGLISH'
	String get brandEyebrow => 'YOUR EVERYDAY, IN ENGLISH';

	/// en: 'Let’s start with you.'
	String get languageTitle => 'Let’s start with you.';

	/// en: 'Your everyday, in English.'
	String get emailTitle => 'Your everyday, in English.';
}

// Path: appUpdate
class Translations$appUpdate$en {
	Translations$appUpdate$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Check update (optional)'
	String get checkOptional => 'Check update (optional)';

	/// en: 'Check update (force)'
	String get checkForce => 'Check update (force)';

	/// en: 'New version available'
	String get updateAvailableTitle => 'New version available';

	/// en: 'Update required'
	String get forceUpdateTitle => 'Update required';

	/// en: 'Version ${version} is available. Update now for the latest fixes and improvements.'
	String updateAvailableDescription({required Object version}) => 'Version ${version} is available. Update now for the latest fixes and improvements.';

	/// en: 'Later'
	String get later => 'Later';

	/// en: 'Update now'
	String get updateNow => 'Update now';

	/// en: 'App store link is unavailable.'
	String get storeUnavailable => 'App store link is unavailable.';

	/// en: 'You're on the latest version.'
	String get upToDate => 'You\'re on the latest version.';
}

// Path: webView
class Translations$webView$en {
	Translations$webView$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Web'
	String get defaultTitle => 'Web';

	/// en: 'Open WebView demo'
	String get openDemo => 'Open WebView demo';

	/// en: 'This link is not allowed: ${url}'
	String linkNotAllowed({required Object url}) => 'This link is not allowed: ${url}';

	/// en: 'Failed to load page'
	String get loadFailed => 'Failed to load page';
}

// Path: photo
class Translations$photo$en {
	Translations$photo$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Name what you see'
	String get title => 'Name what you see';

	/// en: 'Start with a photo'
	String get emptyTitle => 'Start with a photo';

	/// en: 'Take a photo or choose one. We will label what is in it.'
	String get emptyBody => 'Take a photo or choose one. We will label what is in it.';

	/// en: 'Take a photo'
	String get camera => 'Take a photo';

	/// en: 'Choose from album'
	String get gallery => 'Choose from album';

	/// en: 'Finding English words…'
	String get scanning => 'Finding English words…';

	/// en: 'No clear objects found. Try another photo or write it instead.'
	String get noObjects => 'No clear objects found. Try another photo or write it instead.';

	/// en: 'Try again'
	String get retry => 'Try again';

	/// en: 'Choose another photo'
	String get retake => 'Choose another photo';

	/// en: 'Add {count} to timeline'
	String get addToTimeline => 'Add {count} to timeline';

	/// en: '{count} selected'
	String get selectedCount => '{count} selected';

	/// en: 'Choose up to {count}'
	String get selectionLimit => 'Choose up to {count}';

	/// en: 'Could not read this photo. Try again.'
	String get scanFailed => 'Could not read this photo. Try again.';

	/// en: 'Could not add these words. Try again.'
	String get addFailed => 'Could not add these words. Try again.';

	/// en: 'Camera or photo access is off. Turn it on in system settings.'
	String get permissionDenied => 'Camera or photo access is off. Turn it on in system settings.';

	/// en: 'Could not open the camera or photo library.'
	String get pickerFailed => 'Could not open the camera or photo library.';

	/// en: 'Naming the words…'
	String get naming => 'Naming the words…';

	/// en: 'Photo unavailable'
	String get imageUnavailable => 'Photo unavailable';
}

// Path: readme
class Translations$readme$en {
	Translations$readme$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Welcome to Named'
	String get title => 'Welcome to Named';

	/// en: 'Named turns your everyday life into English.'
	String get intro => 'Named turns your everyday life into English.';

	/// en: 'Take a photo: we label the objects, and the words you pick go to your Timeline.'
	String get photo => 'Take a photo: we label the objects, and the words you pick go to your Timeline.';

	/// en: 'Say or write a sentence: get natural English, an explanation, and examples.'
	String get talk => 'Say or write a sentence: get natural English, an explanation, and examples.';

	/// en: 'Open a Timeline card: listen, read usage, or start a Talk.'
	String get timeline => 'Open a Timeline card: listen, read usage, or start a Talk.';

	/// en: 'Name your companion in Me, and it will chat with you.'
	String get companion => 'Name your companion in Me, and it will chat with you.';

	/// en: 'Photos are used for this discovery and stored under your account.'
	String get photoNote => 'Photos are used for this discovery and stored under your account.';

	/// en: 'Start'
	String get start => 'Start';
}

// Path: soul
class Translations$soul$en {
	Translations$soul$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Me'
	String get title => 'Me';

	/// en: 'Your world is growing.'
	String get headline => 'Your world is growing.';

	/// en: 'A quiet record of what you noticed and said.'
	String get subtitle => 'A quiet record of what you noticed and said.';

	/// en: 'Profile'
	String get profileTitle => 'Profile';

	/// en: 'Soul notes'
	String get notes => 'Soul notes';

	/// en: 'Add'
	String get add => 'Add';

	/// en: 'Language'
	String get nativeLanguageShort => 'Language';

	/// en: 'Native language'
	String get nativeLanguage => 'Native language';

	/// en: 'Age'
	String get age => 'Age';

	/// en: 'Gender'
	String get gender => 'Gender';

	/// en: 'years'
	String get years => 'years';

	/// en: 'Not set'
	String get notSet => 'Not set';

	/// en: 'No notes yet.'
	String get noItems => 'No notes yet.';

	/// en: 'Edit'
	String get edit => 'Edit';

	/// en: 'Edit your Soul'
	String get editTitle => 'Edit your Soul';

	/// en: 'These details shape how explanations sound.'
	String get editSubtitle => 'These details shape how explanations sound.';

	/// en: 'Save'
	String get save => 'Save';

	/// en: 'Saving...'
	String get saving => 'Saving...';

	/// en: 'Cancel'
	String get cancel => 'Cancel';

	/// en: 'Native language is required.'
	String get nativeLanguageRequired => 'Native language is required.';

	/// en: 'Enter a valid age.'
	String get invalidAge => 'Enter a valid age.';

	/// en: 'Soul updated.'
	String get saved => 'Soul updated.';

	/// en: 'Source: ${source}'
	String source({required Object source}) => 'Source: ${source}';

	/// en: 'Challenges will appear here.'
	String get rhythmBody => 'Challenges will appear here.';

	/// en: 'Your library'
	String get library => 'Your library';

	/// en: 'Words you kept from moments.'
	String get wordsBody => 'Words you kept from moments.';

	/// en: 'Experiences worth looking back on.'
	String get historyBody => 'Experiences worth looking back on.';

	/// en: 'Add to your Soul'
	String get addItem => 'Add to your Soul';

	/// en: 'What should I remember?'
	String get itemText => 'What should I remember?';

	/// en: 'Enter something first.'
	String get itemRequired => 'Enter something first.';

	/// en: 'Edit this'
	String get editItemTitle => 'Edit this';

	/// en: 'Remove'
	String get deleteItem => 'Remove';

	/// en: 'Remove this?'
	String get deleteConfirmTitle => 'Remove this?';

	/// en: 'It will no longer shape conversations.'
	String get deleteConfirmBody => 'It will no longer shape conversations.';

	/// en: 'Removed.'
	String get deleted => 'Removed.';

	/// en: 'From onboarding'
	String get sourceOnboarding => 'From onboarding';

	/// en: 'You wrote this'
	String get sourceUser => 'You wrote this';

	/// en: 'Learned from talks'
	String get sourceAi => 'Learned from talks';

	/// en: 'Use my Soul'
	String get memoryLabel => 'Use my Soul';

	/// en: 'Turn off to talk without your saved background.'
	String get memoryHint => 'Turn off to talk without your saved background.';
}

// Path: companion
class Translations$companion$en {
	Translations$companion$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Your companion'
	String get title => 'Your companion';

	/// en: 'No name yet'
	String get unnamedSubtitle => 'No name yet';

	/// en: '${name} · learning English with you'
	String namedSubtitle({required Object name}) => '${name} · learning English with you';

	/// en: 'I'm a little cat.'
	String get firstRunTitle => 'I\'m a little cat.';

	/// en: 'I don't have a name yet. Will you give me one?'
	String get firstRunBody => 'I don\'t have a name yet. Will you give me one?';

	/// en: 'Name me'
	String get nameMe => 'Name me';

	/// en: 'Maybe later'
	String get maybeLater => 'Maybe later';

	/// en: 'I still don't have a name. Name me?'
	String get invite => 'I still don\'t have a name. Name me?';

	/// en: 'Hide for now'
	String get hideForNow => 'Hide for now';

	/// en: 'What should I call myself?'
	String get setupTitle => 'What should I call myself?';

	/// en: 'Name'
	String get nameLabel => 'Name';

	/// en: 'e.g. Pip, Momo, Nori'
	String get nameHint => 'e.g. Pip, Momo, Nori';

	/// en: 'I'm a… (optional)'
	String get genderLabel => 'I\'m a… (optional)';

	/// en: 'girl'
	String get genderFemale => 'girl';

	/// en: 'boy'
	String get genderMale => 'boy';

	/// en: 'rather not say'
	String get genderPreferNotToSay => 'rather not say';

	/// en: 'I like… (optional)'
	String get hobbyLabel => 'I like… (optional)';

	/// en: 'e.g. watching clouds, collecting small stones'
	String get hobbyHint => 'e.g. watching clouds, collecting small stones';

	/// en: 'That's my name'
	String get save => 'That\'s my name';

	/// en: 'Save'
	String get saveEdit => 'Save';

	/// en: 'I still need a name.'
	String get nameRequired => 'I still need a name.';

	/// en: 'That name is a little long. Try a shorter one.'
	String get nameTooLong => 'That name is a little long. Try a shorter one.';

	/// en: 'That hobby is a little long. Try a shorter one.'
	String get hobbyTooLong => 'That hobby is a little long. Try a shorter one.';

	/// en: 'I can't quite read that name. Try another?'
	String get nameRejected => 'I can\'t quite read that name. Try another?';

	/// en: 'I can't quite remember that hobby. Try another?'
	String get hobbyRejected => 'I can\'t quite remember that hobby. Try another?';

	/// en: 'How about ${name}?'
	String randomSuggestion({required Object name}) => 'How about ${name}?';

	/// en: 'Use ${name}'
	String useRandom({required Object name}) => 'Use ${name}';

	/// en: 'Could not save. Try again.'
	String get saveFailed => 'Could not save. Try again.';

	/// en: 'Thank you, ${name}. Let's begin.'
	String namedFirstLine({required Object name}) => 'Thank you, ${name}. Let\'s begin.';

	/// en: 'Let's begin'
	String get start => 'Let\'s begin';

	/// en: 'Let's give me a name first.'
	String get gateTitle => 'Let\'s give me a name first.';

	/// en: 'I can't start talking until I have a name.'
	String get gateBody => 'I can\'t start talking until I have a name.';

	/// en: 'Name me'
	String get gateName => 'Name me';

	/// en: 'Pick one for me'
	String get gateRandom => 'Pick one for me';

	/// en: 'Edit'
	String get edit => 'Edit';

	/// en: 'Gender'
	String get gender => 'Gender';

	/// en: 'Hobby'
	String get hobby => 'Hobby';

	/// en: 'Not set'
	String get notSet => 'Not set';

	/// en: 'Could not load your companion.'
	String get loadFailed => 'Could not load your companion.';

	/// en: 'Could not pick a name. Try again.'
	String get randomFailed => 'Could not pick a name. Try again.';

	/// en: 'Profile'
	String get profile => 'Profile';

	/// en: 'I found a little story for you.'
	String get dailyIntro => 'I found a little story for you.';

	late final Translations$companion$greeting$en greeting = Translations$companion$greeting$en._(_root);
}

// Path: navigation
class Translations$navigation$en {
	Translations$navigation$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Explore'
	String get explore => 'Explore';

	/// en: 'Words'
	String get words => 'Words';

	/// en: 'History'
	String get history => 'History';

	/// en: 'Me'
	String get me => 'Me';

	/// en: 'Challenge'
	String get challenge => 'Challenge';
}

// Path: write
class Translations$write$en {
	Translations$write$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Write'
	String get title => 'Write';

	/// en: 'What do you want to understand?'
	String get headline => 'What do you want to understand?';

	/// en: 'Write a word or a sentence you noticed today.'
	String get subtitle => 'Write a word or a sentence you noticed today.';

	/// en: 'Word or sentence'
	String get inputLabel => 'Word or sentence';

	/// en: 'e.g. I noticed a small flower by the road.'
	String get inputHint => 'e.g. I noticed a small flower by the road.';

	/// en: 'Understand'
	String get submit => 'Understand';

	/// en: 'Write something first.'
	String get emptyInput => 'Write something first.';
}

// Path: understand
class Translations$understand$en {
	Translations$understand$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Understand'
	String get title => 'Understand';

	/// en: 'Which one did you mean?'
	String get chooseTitle => 'Which one did you mean?';

	/// en: 'Translation'
	String get translation => 'Translation';

	/// en: 'Example'
	String get example => 'Example';

	/// en: 'Related'
	String get related => 'Related';

	/// en: 'Talk about it'
	String get talk => 'Talk about it';

	/// en: 'Talk about this scene'
	String get talkScene => 'Talk about this scene';

	/// en: 'Could not start the conversation. Try again.'
	String get talkFailed => 'Could not start the conversation. Try again.';

	/// en: 'A small scene'
	String get sceneTitle => 'A small scene';
}

// Path: talk
class Translations$talk$en {
	Translations$talk$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Talk'
	String get title => 'Talk';

	/// en: 'Start with a sentence about this moment.'
	String get emptyScene => 'Start with a sentence about this moment.';

	/// en: 'Start with a sentence about this word.'
	String get empty => 'Start with a sentence about this word.';

	/// en: 'What should we talk about today?'
	String get openerFallback => 'What should we talk about today?';

	/// en: 'Say something...'
	String get inputHint => 'Say something...';

	/// en: 'Send'
	String get send => 'Send';

	/// en: 'Could not send. Try again.'
	String get failed => 'Could not send. Try again.';

	/// en: 'Listen'
	String get playReply => 'Listen';

	/// en: 'Pause'
	String get pauseReply => 'Pause';

	/// en: 'Help me say it'
	String get helpMeSayIt => 'Help me say it';

	/// en: 'Help me say it'
	String get helpTitle => 'Help me say it';

	/// en: 'Say it in Chinese or rough English. I’ll help you put it into natural English.'
	String get helpSubtitle => 'Say it in Chinese or rough English. I’ll help you put it into natural English.';

	/// en: 'What do you want to say?'
	String get helpInputLabel => 'What do you want to say?';

	/// en: 'e.g. 我想说这棵树很漂亮'
	String get helpInputHint => 'e.g. 我想说这棵树很漂亮';

	/// en: 'Find the words'
	String get helpAsk => 'Find the words';

	/// en: 'Finding the words...'
	String get helpThinking => 'Finding the words...';

	/// en: 'You can say'
	String get helpResultTitle => 'You can say';

	/// en: 'Use this'
	String get helpUseThis => 'Use this';

	/// en: 'Another way'
	String get helpAnotherWay => 'Another way';

	/// en: 'Could not help with that. Try again.'
	String get helpFailed => 'Could not help with that. Try again.';

	/// en: 'Write something first.'
	String get helpEmptyInput => 'Write something first.';

	/// en: 'Audio is unavailable.'
	String get audioUnavailable => 'Audio is unavailable.';

	/// en: 'Conversation'
	String get titleFallback => 'Conversation';

	/// en: 'You'
	String get youAvatar => 'You';

	/// en: '${name} is typing...'
	String typing({required Object name}) => '${name} is typing...';

	/// en: 'Word'
	String get wordSheetTitle => 'Word';

	/// en: 'Expression'
	String get expressionSheetTitle => 'Expression';

	/// en: 'Grammar note'
	String get grammarSheetTitle => 'Grammar note';

	/// en: 'Part of speech'
	String get partOfSpeech => 'Part of speech';

	/// en: 'Pronunciation'
	String get pronunciation => 'Pronunciation';

	/// en: 'IPA'
	String get ipa => 'IPA';

	/// en: 'Syllables'
	String get syllables => 'Syllables';

	/// en: 'Vowels'
	String get vowels => 'Vowels';

	/// en: 'Consonants'
	String get consonants => 'Consonants';

	/// en: 'Phonics'
	String get phonics => 'Phonics';

	/// en: 'Listen'
	String get playPronunciation => 'Listen';

	/// en: 'Pause'
	String get pausePronunciation => 'Pause';

	/// en: 'Speak'
	String get speak => 'Speak';

	/// en: 'Listening...'
	String get listening => 'Listening...';

	/// en: 'Transcribing...'
	String get transcribing => 'Transcribing...';

	/// en: 'Stop recording'
	String get stopRecording => 'Stop recording';

	/// en: 'Microphone access is needed.'
	String get microphoneDenied => 'Microphone access is needed.';

	/// en: 'Pattern'
	String get grammarPattern => 'Pattern';

	/// en: 'Add to Words'
	String get addToWords => 'Add to Words';

	/// en: 'Added to Words'
	String get addedToWords => 'Added to Words';

	/// en: 'Could not add. Try again.'
	String get addFailed => 'Could not add. Try again.';

	/// en: '中'
	String get nativeShort => '中';

	/// en: 'Show Chinese'
	String get showNative => 'Show Chinese';

	/// en: 'Hide Chinese'
	String get hideNative => 'Hide Chinese';

	/// en: 'More accurate English'
	String get englishHint => 'More accurate English';

	/// en: 'Playback speed'
	String get speed => 'Playback speed';

	/// en: 'A more natural way'
	String get naturalWay => 'A more natural way';

	/// en: 'You wrote'
	String get youWrote => 'You wrote';

	/// en: 'Use this'
	String get useThis => 'Use this';

	/// en: 'Copy'
	String get copy => 'Copy';

	/// en: 'Copied'
	String get copied => 'Copied';

	/// en: 'Sentence details'
	String get sentenceDetails => 'Sentence details';

	/// en: 'Could not load this sentence.'
	String get sentenceLoadFailed => 'Could not load this sentence.';

	/// en: 'Translation'
	String get translation => 'Translation';

	/// en: 'Explanation'
	String get explanation => 'Explanation';

	/// en: 'Structure'
	String get grammarNotes => 'Structure';

	/// en: 'Chunks'
	String get chunks => 'Chunks';

	/// en: 'Key words'
	String get keyWords => 'Key words';

	/// en: 'Copy English'
	String get copyEnglish => 'Copy English';

	/// en: 'Use my Soul'
	String get memoryLabel => 'Use my Soul';

	/// en: 'Turn off to talk without your saved background.'
	String get memoryHint => 'Turn off to talk without your saved background.';

	/// en: 'Listen to the natural way'
	String get playNaturalWay => 'Listen to the natural way';

	/// en: 'Listen in English'
	String get playEnglish => 'Listen in English';
}

// Path: timeline
class Translations$timeline$en {
	Translations$timeline$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Today'
	String get today => 'Today';

	/// en: 'Yesterday'
	String get yesterday => 'Yesterday';

	/// en: 'What did you see today?'
	String get emptyTitle => 'What did you see today?';

	/// en: 'Name one thing below. It becomes the first card in your timeline.'
	String get emptyCopy => 'Name one thing below. It becomes the first card in your timeline.';

	/// en: 'A word or a short sentence is enough.'
	String get emptyHint => 'A word or a short sentence is enough.';

	/// en: 'What did you see?'
	String get composerHint => 'What did you see?';

	/// en: 'Send'
	String get send => 'Send';

	/// en: 'Could not name that. Try again.'
	String get nameFailed => 'Could not name that. Try again.';

	/// en: 'Common usage'
	String get commonUsage => 'Common usage';

	/// en: 'Example'
	String get example => 'Example';

	/// en: 'Could not load your timeline.'
	String get loadFailed => 'Could not load your timeline.';

	/// en: 'Could not start the conversation. Try again.'
	String get talkFailed => 'Could not start the conversation. Try again.';

	/// en: 'Natural chunks'
	String get chunks => 'Natural chunks';

	/// en: 'Talk about it'
	String get talkAboutIt => 'Talk about it';

	/// en: 'In this scene'
	String get sceneExtensions => 'In this scene';

	/// en: 'US / UK'
	String get usUk => 'US / UK';

	/// en: 'Grammar'
	String get grammar => 'Grammar';

	/// en: 'More details'
	String get moreDetails => 'More details';

	/// en: 'Word details'
	String get wordDetails => 'Word details';

	/// en: 'See translation'
	String get showTranslation => 'See translation';

	/// en: 'Hide translation'
	String get hideTranslation => 'Hide translation';

	/// en: 'Translating…'
	String get translating => 'Translating…';

	/// en: 'Could not load the translation.'
	String get translationFailed => 'Could not load the translation.';

	/// en: 'Play sentence'
	String get playMoment => 'Play sentence';

	/// en: 'Pause sentence'
	String get pauseMoment => 'Pause sentence';

	/// en: 'Play word'
	String get play => 'Play word';

	/// en: 'Pause word'
	String get pause => 'Pause word';

	/// en: 'Playback speed'
	String get speed => 'Playback speed';

	/// en: 'Audio is unavailable.'
	String get audioUnavailable => 'Audio is unavailable.';

	/// en: 'Try “review words” or “start a challenge”.'
	String get commandHint => 'Try “review words” or “start a challenge”.';

	/// en: 'Try “start a challenge”'
	String get composerHintStartChallenge => 'Try “start a challenge”';

	/// en: 'Try “show my challenge”'
	String get composerHintViewChallenges => 'Try “show my challenge”';

	/// en: 'Try “my words”'
	String get composerHintWords => 'Try “my words”';

	/// en: 'Trail'
	String get progressTitle => 'Trail';

	/// en: 'Words'
	String get progressWords => 'Words';

	/// en: 'Talks'
	String get progressConversations => 'Talks';

	/// en: 'Reads'
	String get progressReads => 'Reads';

	/// en: 'Practices'
	String get progressPractices => 'Practices';

	/// en: 'Speak'
	String get speak => 'Speak';

	/// en: 'Stop recording'
	String get stopRecording => 'Stop recording';

	/// en: 'Listening…'
	String get listening => 'Listening…';

	/// en: 'Transcribing…'
	String get transcribing => 'Transcribing…';

	/// en: 'Microphone access is off. Turn it on in system settings.'
	String get micDenied => 'Microphone access is off. Turn it on in system settings.';

	/// en: 'Naming…'
	String get naming => 'Naming…';
}

// Path: practice
class Translations$practice$en {
	Translations$practice$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Practice'
	String get title => 'Practice';

	/// en: 'Understand'
	String get understandTitle => 'Understand';

	/// en: 'Pronounce'
	String get pronounceTitle => 'Pronounce';

	/// en: 'Recognise'
	String get recogniseTitle => 'Recognise';

	/// en: 'Recall'
	String get recallTitle => 'Recall';

	/// en: 'Use in conversation'
	String get useTitle => 'Use in conversation';

	/// en: 'Next'
	String get next => 'Next';

	/// en: 'Finish'
	String get finish => 'Finish';

	/// en: 'Done'
	String get done => 'Done';

	/// en: 'Swipe to move between steps'
	String get swipeHint => 'Swipe to move between steps';

	/// en: 'Finish the current task or exercise to continue.'
	String get swipeBlockedHint => 'Finish the current task or exercise to continue.';

	/// en: 'Practice could not load.'
	String get loadFailed => 'Practice could not load.';

	/// en: 'No words to practice'
	String get emptyTitle => 'No words to practice';

	/// en: 'Save a word first, then come back.'
	String get emptyCopy => 'Save a word first, then come back.';

	/// en: 'Read the meaning and the example.'
	String get understandHint => 'Read the meaning and the example.';

	/// en: 'Listen, then say it back.'
	String get pronounceHint => 'Listen, then say it back.';

	/// en: 'Record'
	String get record => 'Record';

	/// en: 'Stop'
	String get stop => 'Stop';

	/// en: 'Play back'
	String get playback => 'Play back';

	/// en: 'Microphone access is off. You can still listen.'
	String get micDenied => 'Microphone access is off. You can still listen.';

	/// en: 'Recording {seconds}s'
	String get recordingSeconds => 'Recording {seconds}s';

	/// en: 'Up to 10s'
	String get recordingLimit => 'Up to 10s';

	/// en: 'Your context'
	String get contextLabel => 'Your context';

	/// en: 'Which word did you hear?'
	String get recognisePrompt => 'Which word did you hear?';

	/// en: 'Which word fits?'
	String get recogniseSentencePrompt => 'Which word fits?';

	/// en: 'Correct.'
	String get recogniseCorrect => 'Correct.';

	/// en: 'The answer is “{word}”.'
	String get recogniseWrong => 'The answer is “{word}”.';

	/// en: 'Type or say the word.'
	String get recallPrompt => 'Type or say the word.';

	/// en: 'Hints'
	String get recallHint => 'Hints';

	/// en: 'Need a hint?'
	String get needHint => 'Need a hint?';

	/// en: 'Correct.'
	String get recallCorrect => 'Correct.';

	/// en: 'Not quite — the word is “{word}”.'
	String get recallWrong => 'Not quite — the word is “{word}”.';

	/// en: 'First letter'
	String get hintFirstLetter => 'First letter';

	/// en: 'IPA'
	String get hintIpa => 'IPA';

	/// en: 'Audio'
	String get hintAudio => 'Audio';

	/// en: 'Answer'
	String get hintAnswer => 'Answer';

	/// en: 'Say something true about your life with this word.'
	String get usePrompt => 'Say something true about your life with this word.';

	/// en: 'Say something true about your life with “{word}”.'
	String get useOpening => 'Say something true about your life with “{word}”.';

	/// en: 'Type your sentence'
	String get usePlaceholder => 'Type your sentence';

	/// en: 'Conversation complete'
	String get useDonePlaceholder => 'Conversation complete';

	/// en: 'Send'
	String get send => 'Send';

	/// en: 'Sending...'
	String get sending => 'Sending...';

	/// en: '{count} more turns'
	String get useTurnsLeft => '{count} more turns';

	/// en: 'Two replies done. Tap Finish when you're ready.'
	String get useTurnsDone => 'Two replies done. Tap Finish when you\'re ready.';

	/// en: 'Could not send. Try again.'
	String get useError => 'Could not send. Try again.';

	/// en: 'Translation'
	String get translationLabel => 'Translation';

	/// en: 'More natural'
	String get recastLabel => 'More natural';

	/// en: 'Practice complete'
	String get completeTitle => 'Practice complete';

	/// en: 'You have practiced this word {count} times.'
	String get completeCount => 'You have practiced this word {count} times.';

	/// en: 'Hints used: {count}'
	String get hintsUsed => 'Hints used: {count}';

	/// en: 'Replies: {count}'
	String get repliesCount => 'Replies: {count}';

	/// en: 'Practice another'
	String get practiceAnother => 'Practice another';

	/// en: 'Leave practice?'
	String get leaveTitle => 'Leave practice?';

	/// en: 'This session will not be saved.'
	String get leaveBody => 'This session will not be saved.';

	/// en: 'Leave'
	String get leaveConfirm => 'Leave';

	/// en: 'Keep practicing'
	String get leaveCancel => 'Keep practicing';

	/// en: 'Try again'
	String get retry => 'Try again';
}

// Path: talks
class Translations$talks$en {
	Translations$talks$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Talks'
	String get title => 'Talks';

	/// en: 'No talks yet.'
	String get empty => 'No talks yet.';

	/// en: 'Open a word and tap “Talk about it”.'
	String get emptyHint => 'Open a word and tap “Talk about it”.';

	/// en: 'Could not load your talks.'
	String get loadFailed => 'Could not load your talks.';
}

// Path: reads
class Translations$reads$en {
	Translations$reads$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Reads'
	String get title => 'Reads';

	/// en: 'No readings yet.'
	String get empty => 'No readings yet.';

	/// en: 'Your daily reading will appear here.'
	String get emptyHint => 'Your daily reading will appear here.';

	/// en: 'Could not load your readings.'
	String get loadFailed => 'Could not load your readings.';
}

// Path: words
class Translations$words$en {
	Translations$words$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Words'
	String get title => 'Words';

	/// en: 'Vocabulary notebook'
	String get notebookEyebrow => 'Vocabulary notebook';

	/// en: 'Tried'
	String get attempted => 'Tried';

	/// en: 'Your words'
	String get yourWords => 'Your words';

	/// en: '${count} words'
	String totalWords({required Object count}) => '${count} words';

	/// en: '+${count} this week'
	String newThisWeek({required Object count}) => '+${count} this week';

	/// en: '${count} used in Talk'
	String usedInTalkThisWeek({required Object count}) => '${count} used in Talk';

	/// en: 'Needs a revisit'
	String get needsReview => 'Needs a revisit';

	/// en: 'Known'
	String get known => 'Known';

	/// en: 'Show known'
	String get showKnown => 'Show known';

	/// en: 'Hide known'
	String get hideKnown => 'Hide known';

	/// en: 'I know this'
	String get knowThis => 'I know this';

	/// en: 'Still learning'
	String get stillLearning => 'Still learning';

	/// en: 'seen ${count}×'
	String seenTimes({required Object count}) => 'seen ${count}×';

	/// en: 'Could not load your words.'
	String get loadFailed => 'Could not load your words.';

	/// en: 'Named words will appear here.'
	String get empty => 'Named words will appear here.';

	/// en: 'Add to words'
	String get addToWords => 'Add to words';

	/// en: 'In your words'
	String get addedToWords => 'In your words';

	/// en: 'Could not add this word. Try again.'
	String get addFailed => 'Could not add this word. Try again.';

	/// en: 'Looking up this word...'
	String get lookingUp => 'Looking up this word...';

	/// en: 'Loading more details…'
	String get loadingMore => 'Loading more details…';
}

// Path: history
class Translations$history$en {
	Translations$history$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'History'
	String get title => 'History';

	/// en: 'No experiences yet.'
	String get empty => 'No experiences yet.';

	/// en: '${name} will bring something back here after your talks.'
	String emptyHint({required Object name}) => '${name} will bring something back here after your talks.';

	/// en: 'Could not load your history.'
	String get loadFailed => 'Could not load your history.';

	/// en: 'Could not load this experience.'
	String get detailFailed => 'Could not load this experience.';

	/// en: 'Life experience'
	String get life => 'Life experience';

	/// en: 'Learning experience'
	String get learning => 'Learning experience';

	/// en: 'From conversation'
	String get fromConversation => 'From conversation';

	/// en: 'Open conversation'
	String get openConversation => 'Open conversation';

	/// en: 'Evidence'
	String get evidence => 'Evidence';

	/// en: 'Expressions'
	String get expressions => 'Expressions';

	/// en: 'Experience'
	String get detailTitle => 'Experience';

	/// en: 'Open source'
	String get openFocus => 'Open source';
}

// Path: challenge
class Translations$challenge$en {
	Translations$challenge$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Challenges'
	String get title => 'Challenges';

	/// en: 'YOUR RHYTHM'
	String get eyebrow => 'YOUR RHYTHM';

	/// en: 'In progress'
	String get active => 'In progress';

	/// en: 'Past explorations'
	String get ended => 'Past explorations';

	/// en: 'No challenges yet.'
	String get empty => 'No challenges yet.';

	/// en: 'Start a challenge'
	String get start => 'Start a challenge';

	/// en: 'Start a challenge'
	String get startShort => 'Start a challenge';

	/// en: 'Continue'
	String get kContinue => 'Continue';

	/// en: 'End this round'
	String get end => 'End this round';

	/// en: 'End this round? Your words, moments, and conversations stay available.'
	String get endConfirm => 'End this round? Your words, moments, and conversations stay available.';

	/// en: 'Name'
	String get name => 'Name';

	/// en: 'e.g. Small discoveries around me'
	String get nameHint => 'e.g. Small discoveries around me';

	/// en: 'Intention (optional)'
	String get theme => 'Intention (optional)';

	/// en: 'e.g. Use these words at work'
	String get themeHint => 'e.g. Use these words at work';

	/// en: 'Plan'
	String get duration => 'Plan';

	/// en: '2 days'
	String get twoDays => '2 days';

	/// en: 'One week'
	String get oneWeek => 'One week';

	/// en: 'Custom'
	String get custom => 'Custom';

	/// en: 'days'
	String get days => 'days';

	/// en: 'Choose your discoveries'
	String get chooseContent => 'Choose your discoveries';

	/// en: '{count} selected'
	String get selectedCount => '{count} selected';

	/// en: 'Search discoveries'
	String get searchHint => 'Search discoveries';

	/// en: 'All'
	String get filterAll => 'All';

	/// en: 'Words'
	String get filterWords => 'Words';

	/// en: 'Moments'
	String get filterMoments => 'Moments';

	/// en: '3–7 works well'
	String get chooseHint => '3–7 works well';

	/// en: 'No matches.'
	String get noMatches => 'No matches.';

	/// en: '{count} items · {days} days'
	String get planPreview => '{count} items · {days} days';

	/// en: 'Your plan'
	String get planPreviewHint => 'Your plan';

	/// en: 'Discover a word or moment first.'
	String get noContent => 'Discover a word or moment first.';

	/// en: 'Add your own'
	String get addManual => 'Add your own';

	/// en: 'Type a word or a short sentence'
	String get addManualHint => 'Type a word or a short sentence';

	/// en: 'Add'
	String get addManualAction => 'Add';

	/// en: 'Could not add that. Try again.'
	String get addFailed => 'Could not add that. Try again.';

	/// en: 'Start this challenge'
	String get create => 'Start this challenge';

	/// en: 'Could not start the challenge.'
	String get createFailed => 'Could not start the challenge.';

	/// en: 'Finish your current challenge first.'
	String get activeExists => 'Finish your current challenge first.';

	/// en: 'Practiced'
	String get progress => 'Practiced';

	/// en: '{visited} / {total} practiced'
	String get visitedOf => '{visited} / {total} practiced';

	/// en: 'Mark as practiced'
	String get markPracticed => 'Mark as practiced';

	/// en: 'Your plan is due. Continue or end when you are ready.'
	String get due => 'Your plan is due. Continue or end when you are ready.';

	/// en: '{count} days left'
	String get daysLeft => '{count} days left';

	/// en: '{count} day left'
	String get dayLeft => '{count} day left';

	/// en: 'Due today'
	String get dueToday => 'Due today';

	/// en: 'Start practice'
	String get practiceStart => 'Start practice';

	/// en: 'Practice today'
	String get practiceToday => 'Practice today';

	/// en: 'Day {day} of {total}'
	String get journey => 'Day {day} of {total}';

	/// en: '{count} to practice today'
	String get toPractice => '{count} to practice today';

	/// en: 'Today done'
	String get todayDone => 'Today done';

	/// en: 'All practiced'
	String get allPracticed => 'All practiced';

	/// en: 'Today'
	String get today => 'Today';

	/// en: 'Other plans'
	String get otherPlans => 'Other plans';

	/// en: 'Finish round'
	String get finishRound => 'Finish round';

	/// en: 'You practiced {visited} of {total} in this round.'
	String get roundRecap => 'You practiced {visited} of {total} in this round.';

	/// en: 'See all'
	String get seeAll => 'See all';

	/// en: '{count} plans'
	String get plansCount => '{count} plans';

	/// en: 'Details'
	String get details => 'Details';

	/// en: 'Practice'
	String get practiceTitle => 'Practice';

	/// en: 'Listen & say it'
	String get practiceListenSay => 'Listen & say it';

	/// en: 'Sounds right'
	String get practiceSayOk => 'Sounds right';

	/// en: 'Try saying it again'
	String get practiceSayRetry => 'Try saying it again';

	/// en: 'Listen'
	String get practiceListen => 'Listen';

	/// en: 'Say it'
	String get practiceSpeak => 'Say it';

	/// en: 'Practice'
	String get practiceExercise => 'Practice';

	/// en: 'Next'
	String get practiceNext => 'Next';

	/// en: 'Record'
	String get practiceRecord => 'Record';

	/// en: 'Stop'
	String get practiceStop => 'Stop';

	/// en: 'Play back'
	String get practicePlayback => 'Play back';

	/// en: 'Skip'
	String get practiceSkip => 'Skip';

	/// en: 'Check'
	String get practiceCheck => 'Check';

	/// en: 'Correct'
	String get practiceCorrect => 'Correct';

	/// en: 'Not quite'
	String get practiceIncorrect => 'Not quite';

	/// en: 'Answer: {answer}'
	String get practiceAnswer => 'Answer: {answer}';

	/// en: 'You practiced {count} today'
	String get practiceRecap => 'You practiced {count} today';

	/// en: 'Done'
	String get practiceDone => 'Done';

	/// en: 'Type your answer'
	String get practicePlaceholder => 'Type your answer';

	/// en: 'Listen, then say it.'
	String get practiceListenHint => 'Listen, then say it.';

	/// en: 'Say it out loud, then play it back.'
	String get practiceSpeakHint => 'Say it out loud, then play it back.';

	/// en: 'Finish this to mark it practiced.'
	String get practiceExerciseHint => 'Finish this to mark it practiced.';

	/// en: 'Microphone unavailable; you can skip.'
	String get practiceMicDenied => 'Microphone unavailable; you can skip.';

	/// en: 'Listen, then say the whole sentence.'
	String get practiceSentenceHint => 'Listen, then say the whole sentence.';

	/// en: 'Listen and type the sentence.'
	String get practiceDictation => 'Listen and type the sentence.';

	/// en: 'Fill in the blank.'
	String get practiceCloze => 'Fill in the blank.';

	/// en: 'Translate into English.'
	String get practiceTranslate => 'Translate into English.';

	/// en: 'Write your own sentence using “{word}”.'
	String get practiceFreePrompt => 'Write your own sentence using “{word}”.';

	/// en: 'Sample: {answer}'
	String get practiceModel => 'Sample: {answer}';

	/// en: 'This round'
	String get content => 'This round';

	/// en: 'Open'
	String get open => 'Open';

	/// en: 'Word'
	String get word => 'Word';

	/// en: 'Moment'
	String get moment => 'Moment';

	/// en: 'Could not load challenges.'
	String get loadFailed => 'Could not load challenges.';

	/// en: 'Could not load this challenge.'
	String get detailFailed => 'Could not load this challenge.';

	/// en: 'Done'
	String get complete => 'Done';

	/// en: 'Start a challenge'
	String get challengeStart => 'Start a challenge';

	/// en: 'Continue your challenge'
	String get challengeContinue => 'Continue your challenge';
}

// Path: daily
class Translations$daily$en {
	Translations$daily$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Daily listen/read'
	String get title => 'Daily listen/read';

	/// en: 'A short reading made from your words.'
	String get body => 'A short reading made from your words.';

	/// en: 'Today's reading'
	String get today => 'Today\'s reading';

	/// en: 'Listen'
	String get listen => 'Listen';

	/// en: 'Pause'
	String get pause => 'Pause';

	/// en: 'Audio unavailable'
	String get audioUnavailable => 'Audio unavailable';

	/// en: 'Think about it'
	String get question => 'Think about it';

	/// en: 'Words in this reading'
	String get targetWords => 'Words in this reading';

	/// en: 'Back 10 seconds'
	String get back10 => 'Back 10 seconds';

	/// en: 'Forward 10 seconds'
	String get forward10 => 'Forward 10 seconds';

	/// en: 'Show translation'
	String get translate => 'Show translation';

	/// en: 'Hide translation'
	String get hideTranslation => 'Hide translation';

	/// en: 'Translation unavailable'
	String get translationUnavailable => 'Translation unavailable';

	/// en: 'Today's story'
	String get taskToday => 'Today\'s story';

	/// en: 'Daily story'
	String get taskPast => 'Daily story';

	/// en: '2–3 min · Made with your words'
	String get taskUnread => '2–3 min · Made with your words';

	/// en: 'Read today · {streak}-day streak'
	String get taskDone => 'Read today · {streak}-day streak';

	/// en: 'Read'
	String get read => 'Read';

	/// en: 'Read again'
	String get readAgain => 'Read again';

	/// en: 'I finished'
	String get finish => 'I finished';

	/// en: 'Today's reading complete'
	String get completeTitle => 'Today\'s reading complete';

	/// en: '{minutes} min · {words} words · {targets} target words'
	String get completeStats => '{minutes} min · {words} words · {targets} target words';

	/// en: '{count}-day streak'
	String get streakDays => '{count}-day streak';

	/// en: 'A new story tomorrow.'
	String get newStoryTomorrow => 'A new story tomorrow.';

	/// en: 'MADE WITH YOUR WORDS'
	String get madeWith => 'MADE WITH YOUR WORDS';

	/// en: 'A short story built from words you saved recently.'
	String get madeWithBody => 'A short story built from words you saved recently.';

	/// en: 'Could not save your reading.'
	String get completeUnavailable => 'Could not save your reading.';

	/// en: 'Reading complete'
	String get completeTitlePast => 'Reading complete';

	/// en: 'Your daily story is ready'
	String get reminderTitle => 'Your daily story is ready';

	/// en: 'A short reading made from your words. 2–3 min.'
	String get reminderBody => 'A short reading made from your words. 2–3 min.';

	/// en: 'Dark reading'
	String get darkReading => 'Dark reading';

	/// en: 'Light reading'
	String get lightReading => 'Light reading';

	/// en: '{minutes} min · {words} words'
	String get completeSummary => '{minutes} min · {words} words';

	/// en: 'Playback speed'
	String get speed => 'Playback speed';

	/// en: 'Preparing today's story…'
	String get preparing => 'Preparing today\'s story…';

	/// en: 'Writing and recording your reading.'
	String get preparingBody => 'Writing and recording your reading.';

	/// en: 'Useful English'
	String get usefulEnglish => 'Useful English';

	/// en: 'Tap a word to see its meaning.'
	String get glossaryHint => 'Tap a word to see its meaning.';
}

// Path: ask
class Translations$ask$en {
	Translations$ask$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Ask'
	String get title => 'Ask';

	/// en: 'Ask a question'
	String get entryTooltip => 'Ask a question';

	/// en: 'Ask anything...'
	String get placeholder => 'Ask anything...';

	/// en: 'What are you curious about?'
	String get emptyTitle => 'What are you curious about?';

	/// en: 'Ask about a word, a sentence, or anything you want to understand.'
	String get emptyBody => 'Ask about a word, a sentence, or anything you want to understand.';

	/// en: 'Thinking...'
	String get thinking => 'Thinking...';

	/// en: 'Could not answer that. Try again.'
	String get error => 'Could not answer that. Try again.';

	/// en: 'Could not load this question.'
	String get loadFailed => 'Could not load this question.';

	/// en: 'Try again'
	String get retry => 'Try again';

	/// en: 'Named'
	String get named => 'Named';

	/// en: 'I'm ${name}. Let's look at English together — a word, a sentence, or why something sounds the way it does.'
	String companionGreeting({required Object name}) => 'I\'m ${name}. Let\'s look at English together — a word, a sentence, or why something sounds the way it does.';

	/// en: 'In your language'
	String get native => 'In your language';

	/// en: 'Send question'
	String get send => 'Send question';

	/// en: 'Recent questions'
	String get recent => 'Recent questions';

	/// en: 'Question thread'
	String get thread => 'Question thread';

	/// en: 'From this context'
	String get context => 'From this context';

	/// en: 'Ask a follow-up...'
	String get followUpHint => 'Ask a follow-up...';

	/// en: 'Ask follow-up'
	String get followUp => 'Ask follow-up';

	/// en: 'Delete thread'
	String get delete => 'Delete thread';

	/// en: 'Delete this question thread?'
	String get deleteConfirm => 'Delete this question thread?';

	/// en: 'Cancel'
	String get cancel => 'Cancel';

	/// en: 'Delete'
	String get deleteAction => 'Delete';

	/// en: 'Try asking'
	String get suggestions => 'Try asking';

	/// en: 'What does this mean here?'
	String get suggestion1 => 'What does this mean here?';

	/// en: 'Why is this grammar used?'
	String get suggestion2 => 'Why is this grammar used?';

	/// en: 'Make this sentence more natural.'
	String get suggestion3 => 'Make this sentence more natural.';

	/// en: 'Your questions will appear here.'
	String get emptyHistory => 'Your questions will appear here.';

	/// en: 'Confident'
	String get confidenceHigh => 'Confident';

	/// en: 'Fairly confident'
	String get confidenceMedium => 'Fairly confident';

	/// en: 'Not fully sure'
	String get confidenceLow => 'Not fully sure';

	/// en: 'Helpful'
	String get helpful => 'Helpful';

	/// en: 'Not helpful'
	String get notHelpful => 'Not helpful';

	/// en: 'Could not save feedback.'
	String get feedbackError => 'Could not save feedback.';

	/// en: 'Ask me anything about English — a word, a sentence, or why something sounds the way it does.'
	String get agentGreeting => 'Ask me anything about English — a word, a sentence, or why something sounds the way it does.';
}

// Path: companion.greeting
class Translations$companion$greeting$en {
	Translations$companion$greeting$en._(this._root);

	final Translations _root; // ignore: unused_field

	// Translations

	/// en: 'Hi, I'm glad you're here.'
	String get hi => 'Hi, I\'m glad you\'re here.';

	/// en: 'Welcome back. It's good to see you.'
	String get welcomeBack => 'Welcome back. It\'s good to see you.';

	/// en: 'You've kept ${count} words. Each one is a little piece of your world.'
	String words({required Object count}) => 'You\'ve kept ${count} words. Each one is a little piece of your world.';

	/// en: 'You've had ${count} talks. Each one made your English a little more yours.'
	String talks({required Object count}) => 'You\'ve had ${count} talks. Each one made your English a little more yours.';

	/// en: 'You've practiced ${count} words. They're starting to feel like yours.'
	String practices({required Object count}) => 'You\'ve practiced ${count} words. They\'re starting to feel like yours.';

	/// en: 'You've finished ${count} reads. That's ${count} stories you get to keep.'
	String reads({required Object count}) => 'You\'ve finished ${count} reads. That\'s ${count} stories you get to keep.';

	/// en: 'What caught your eye today? I'd love to hear about it.'
	String get empty => 'What caught your eye today? I\'d love to hear about it.';

	/// en: 'Let's begin'
	String get dismiss => 'Let\'s begin';
}

/// The flat map containing all translations for locale <en>.
/// Only for edge cases! For simple maps, use the map function of this library.
///
/// The Dart AOT compiler has issues with very large switch statements,
/// so the map is split into smaller functions (512 entries each).
extension on Translations {
	dynamic _flatMapFunction(String path) {
		return switch (path) {
			'app.name' => 'Named',
			'app.openApiDemo' => 'Open API demo',
			'app.languageSettings' => 'Language',
			'common.loadFailed' => 'Couldn\'t load. Please try again.',
			'common.retry' => 'Retry',
			'common.somethingWentWrong' => 'Something went wrong',
			'common.pleaseTryAgain' => 'Please try again.',
			'common.noDataHere' => 'No data here',
			'common.tryAgain' => 'Try again',
			'common.environment' => 'Environment',
			'common.apiBaseUrl' => 'API Base URL',
			'common.sendCode' => 'Send code',
			'common.sendingCode' => 'Sending...',
			'common.confirm' => 'Confirm',
			'common.cancel' => 'Cancel',
			'common.close' => 'Close',
			'common.comingSoon' => 'Coming next.',
			'notFound.title' => 'Page not found',
			'notFound.description' => 'The page you requested does not exist.',
			'notFound.noRoute' => ({required Object location}) => 'No route matches ${location}.',
			'error.unknown' => 'Something went wrong. Please try again.',
			'error.network' => 'Network connection failed. Please check your connection and try again.',
			'error.timeout' => 'Request timed out. Please try again.',
			'error.cancelled' => 'Request was cancelled.',
			'error.badRequest' => 'Invalid request. Please check your input.',
			'error.serverError' => 'Server error. Please try again later.',
			'error.unauthorized' => 'Session expired. Please sign in again.',
			'todoDemo.title' => 'Todo Demo',
			'todoDemo.loading' => 'Loading todo...',
			'todoDemo.completedYes' => 'yes',
			'todoDemo.completedNo' => 'no',
			'todoDemo.completedLabel' => ({required Object value}) => 'Completed: ${value}',
			'todoDemo.todoNumber' => ({required Object id}) => 'Todo #${id}',
			'todoDemo.loadFailed' => 'Failed to load todo',
			'todoDemo.mockEnabled' => 'USE_MOCK_API is on — empty/error scenarios run locally.',
			'todoDemo.mockDisabled' => 'USE_MOCK_API is off — success uses the remote API; empty/error still use local mock.',
			'todoDemo.scenarioSuccess' => 'Success',
			'todoDemo.scenarioEmpty' => 'Empty',
			'todoDemo.scenarioError' => 'Error',
			'todoDemo.emptyTitle' => 'No todo',
			'todoDemo.emptyMessage' => 'This is the empty state for the API demo.',
			'settings.title' => 'Settings',
			'settings.language' => 'Language',
			'settings.theme' => 'Theme',
			'settings.themeTitle' => 'Theme',
			'settings.themeCobalt' => 'Ink & Cobalt',
			'settings.themeCobaltDescription' => 'Clean and modern',
			'settings.themeParchment' => 'Ink & Parchment',
			'settings.themeParchmentDescription' => 'Warm and editorial',
			'settings.themePlum' => 'Plum & Sand',
			'settings.themePlumDescription' => 'Distinctive and warm',
			'settings.themeSky' => 'Ink & Linen',
			'settings.themeSkyDescription' => 'Calm and bright',
			'settings.defaultLabel' => 'Default',
			'settings.signOut' => 'Sign out',
			'settings.languageTitle' => 'Language',
			'settings.english' => 'English',
			'settings.chinese' => 'Chinese',
			'settings.reminder' => 'Daily reminder',
			'settings.reminderHint' => 'A quiet nudge when your story is ready.',
			'settings.reminderTime' => 'Reminder time',
			'settings.notificationsDenied' => 'Notifications are disabled. Allow them in system settings.',
			'auth.signInTitle' => 'Sign in',
			'auth.devSignIn' => 'Dev Sign In',
			'auth.devSignInHint' => 'Writes a fake token so you can verify the auth session skeleton locally.',
			'auth.signOut' => 'Sign out',
			'auth.nativeLanguageIntro' => 'Choose the language you want explanations in. You can change it later.',
			'auth.emailIntro' => 'Sign in with your email. We will send a 6-digit code.',
			'auth.nativeLanguage' => 'Native language',
			'auth.nativeLanguageHint' => 'e.g. zh, en, es',
			'auth.continueLabel' => 'Continue',
			'auth.alreadyHaveAccount' => 'I already have an account',
			'auth.email' => 'Email',
			'auth.emailHint' => 'you@example.com',
			'auth.code' => 'Verification code',
			'auth.codeSentTo' => 'Code sent to {email}',
			'auth.verify' => 'Verify',
			'auth.verifying' => 'Verifying...',
			'auth.back' => 'Back',
			'auth.invalidEmail' => 'Enter a valid email.',
			'auth.invalidCode' => 'Enter the 6-digit code.',
			'auth.nativeLanguageRequired' => 'Choose your native language.',
			'auth.brandEyebrow' => 'YOUR EVERYDAY, IN ENGLISH',
			'auth.languageTitle' => 'Let’s start with you.',
			'auth.emailTitle' => 'Your everyday, in English.',
			'appUpdate.checkOptional' => 'Check update (optional)',
			'appUpdate.checkForce' => 'Check update (force)',
			'appUpdate.updateAvailableTitle' => 'New version available',
			'appUpdate.forceUpdateTitle' => 'Update required',
			'appUpdate.updateAvailableDescription' => ({required Object version}) => 'Version ${version} is available. Update now for the latest fixes and improvements.',
			'appUpdate.later' => 'Later',
			'appUpdate.updateNow' => 'Update now',
			'appUpdate.storeUnavailable' => 'App store link is unavailable.',
			'appUpdate.upToDate' => 'You\'re on the latest version.',
			'webView.defaultTitle' => 'Web',
			'webView.openDemo' => 'Open WebView demo',
			'webView.linkNotAllowed' => ({required Object url}) => 'This link is not allowed: ${url}',
			'webView.loadFailed' => 'Failed to load page',
			'photo.title' => 'Name what you see',
			'photo.emptyTitle' => 'Start with a photo',
			'photo.emptyBody' => 'Take a photo or choose one. We will label what is in it.',
			'photo.camera' => 'Take a photo',
			'photo.gallery' => 'Choose from album',
			'photo.scanning' => 'Finding English words…',
			'photo.noObjects' => 'No clear objects found. Try another photo or write it instead.',
			'photo.retry' => 'Try again',
			'photo.retake' => 'Choose another photo',
			'photo.addToTimeline' => 'Add {count} to timeline',
			'photo.selectedCount' => '{count} selected',
			'photo.selectionLimit' => 'Choose up to {count}',
			'photo.scanFailed' => 'Could not read this photo. Try again.',
			'photo.addFailed' => 'Could not add these words. Try again.',
			'photo.permissionDenied' => 'Camera or photo access is off. Turn it on in system settings.',
			'photo.pickerFailed' => 'Could not open the camera or photo library.',
			'photo.naming' => 'Naming the words…',
			'photo.imageUnavailable' => 'Photo unavailable',
			'readme.title' => 'Welcome to Named',
			'readme.intro' => 'Named turns your everyday life into English.',
			'readme.photo' => 'Take a photo: we label the objects, and the words you pick go to your Timeline.',
			'readme.talk' => 'Say or write a sentence: get natural English, an explanation, and examples.',
			'readme.timeline' => 'Open a Timeline card: listen, read usage, or start a Talk.',
			'readme.companion' => 'Name your companion in Me, and it will chat with you.',
			'readme.photoNote' => 'Photos are used for this discovery and stored under your account.',
			'readme.start' => 'Start',
			'soul.title' => 'Me',
			'soul.headline' => 'Your world is growing.',
			'soul.subtitle' => 'A quiet record of what you noticed and said.',
			'soul.profileTitle' => 'Profile',
			'soul.notes' => 'Soul notes',
			'soul.add' => 'Add',
			'soul.nativeLanguageShort' => 'Language',
			'soul.nativeLanguage' => 'Native language',
			'soul.age' => 'Age',
			'soul.gender' => 'Gender',
			'soul.years' => 'years',
			'soul.notSet' => 'Not set',
			'soul.noItems' => 'No notes yet.',
			'soul.edit' => 'Edit',
			'soul.editTitle' => 'Edit your Soul',
			'soul.editSubtitle' => 'These details shape how explanations sound.',
			'soul.save' => 'Save',
			'soul.saving' => 'Saving...',
			'soul.cancel' => 'Cancel',
			'soul.nativeLanguageRequired' => 'Native language is required.',
			'soul.invalidAge' => 'Enter a valid age.',
			'soul.saved' => 'Soul updated.',
			'soul.source' => ({required Object source}) => 'Source: ${source}',
			'soul.rhythmBody' => 'Challenges will appear here.',
			'soul.library' => 'Your library',
			'soul.wordsBody' => 'Words you kept from moments.',
			'soul.historyBody' => 'Experiences worth looking back on.',
			'soul.addItem' => 'Add to your Soul',
			'soul.itemText' => 'What should I remember?',
			'soul.itemRequired' => 'Enter something first.',
			'soul.editItemTitle' => 'Edit this',
			'soul.deleteItem' => 'Remove',
			'soul.deleteConfirmTitle' => 'Remove this?',
			'soul.deleteConfirmBody' => 'It will no longer shape conversations.',
			'soul.deleted' => 'Removed.',
			'soul.sourceOnboarding' => 'From onboarding',
			'soul.sourceUser' => 'You wrote this',
			'soul.sourceAi' => 'Learned from talks',
			'soul.memoryLabel' => 'Use my Soul',
			'soul.memoryHint' => 'Turn off to talk without your saved background.',
			'companion.title' => 'Your companion',
			'companion.unnamedSubtitle' => 'No name yet',
			'companion.namedSubtitle' => ({required Object name}) => '${name} · learning English with you',
			'companion.firstRunTitle' => 'I\'m a little cat.',
			'companion.firstRunBody' => 'I don\'t have a name yet. Will you give me one?',
			'companion.nameMe' => 'Name me',
			'companion.maybeLater' => 'Maybe later',
			'companion.invite' => 'I still don\'t have a name. Name me?',
			'companion.hideForNow' => 'Hide for now',
			'companion.setupTitle' => 'What should I call myself?',
			'companion.nameLabel' => 'Name',
			'companion.nameHint' => 'e.g. Pip, Momo, Nori',
			'companion.genderLabel' => 'I\'m a… (optional)',
			'companion.genderFemale' => 'girl',
			'companion.genderMale' => 'boy',
			'companion.genderPreferNotToSay' => 'rather not say',
			'companion.hobbyLabel' => 'I like… (optional)',
			'companion.hobbyHint' => 'e.g. watching clouds, collecting small stones',
			'companion.save' => 'That\'s my name',
			'companion.saveEdit' => 'Save',
			'companion.nameRequired' => 'I still need a name.',
			'companion.nameTooLong' => 'That name is a little long. Try a shorter one.',
			'companion.hobbyTooLong' => 'That hobby is a little long. Try a shorter one.',
			'companion.nameRejected' => 'I can\'t quite read that name. Try another?',
			'companion.hobbyRejected' => 'I can\'t quite remember that hobby. Try another?',
			'companion.randomSuggestion' => ({required Object name}) => 'How about ${name}?',
			'companion.useRandom' => ({required Object name}) => 'Use ${name}',
			'companion.saveFailed' => 'Could not save. Try again.',
			'companion.namedFirstLine' => ({required Object name}) => 'Thank you, ${name}. Let\'s begin.',
			'companion.start' => 'Let\'s begin',
			'companion.gateTitle' => 'Let\'s give me a name first.',
			'companion.gateBody' => 'I can\'t start talking until I have a name.',
			'companion.gateName' => 'Name me',
			'companion.gateRandom' => 'Pick one for me',
			'companion.edit' => 'Edit',
			'companion.gender' => 'Gender',
			'companion.hobby' => 'Hobby',
			'companion.notSet' => 'Not set',
			'companion.loadFailed' => 'Could not load your companion.',
			'companion.randomFailed' => 'Could not pick a name. Try again.',
			'companion.profile' => 'Profile',
			'companion.dailyIntro' => 'I found a little story for you.',
			'companion.greeting.hi' => 'Hi, I\'m glad you\'re here.',
			'companion.greeting.welcomeBack' => 'Welcome back. It\'s good to see you.',
			'companion.greeting.words' => ({required Object count}) => 'You\'ve kept ${count} words. Each one is a little piece of your world.',
			'companion.greeting.talks' => ({required Object count}) => 'You\'ve had ${count} talks. Each one made your English a little more yours.',
			'companion.greeting.practices' => ({required Object count}) => 'You\'ve practiced ${count} words. They\'re starting to feel like yours.',
			'companion.greeting.reads' => ({required Object count}) => 'You\'ve finished ${count} reads. That\'s ${count} stories you get to keep.',
			'companion.greeting.empty' => 'What caught your eye today? I\'d love to hear about it.',
			'companion.greeting.dismiss' => 'Let\'s begin',
			'navigation.explore' => 'Explore',
			'navigation.words' => 'Words',
			'navigation.history' => 'History',
			'navigation.me' => 'Me',
			'navigation.challenge' => 'Challenge',
			'write.title' => 'Write',
			'write.headline' => 'What do you want to understand?',
			'write.subtitle' => 'Write a word or a sentence you noticed today.',
			'write.inputLabel' => 'Word or sentence',
			'write.inputHint' => 'e.g. I noticed a small flower by the road.',
			'write.submit' => 'Understand',
			'write.emptyInput' => 'Write something first.',
			'understand.title' => 'Understand',
			'understand.chooseTitle' => 'Which one did you mean?',
			'understand.translation' => 'Translation',
			'understand.example' => 'Example',
			'understand.related' => 'Related',
			'understand.talk' => 'Talk about it',
			'understand.talkScene' => 'Talk about this scene',
			'understand.talkFailed' => 'Could not start the conversation. Try again.',
			'understand.sceneTitle' => 'A small scene',
			'talk.title' => 'Talk',
			'talk.emptyScene' => 'Start with a sentence about this moment.',
			'talk.empty' => 'Start with a sentence about this word.',
			'talk.openerFallback' => 'What should we talk about today?',
			'talk.inputHint' => 'Say something...',
			'talk.send' => 'Send',
			'talk.failed' => 'Could not send. Try again.',
			'talk.playReply' => 'Listen',
			'talk.pauseReply' => 'Pause',
			'talk.helpMeSayIt' => 'Help me say it',
			'talk.helpTitle' => 'Help me say it',
			'talk.helpSubtitle' => 'Say it in Chinese or rough English. I’ll help you put it into natural English.',
			'talk.helpInputLabel' => 'What do you want to say?',
			'talk.helpInputHint' => 'e.g. 我想说这棵树很漂亮',
			'talk.helpAsk' => 'Find the words',
			'talk.helpThinking' => 'Finding the words...',
			'talk.helpResultTitle' => 'You can say',
			'talk.helpUseThis' => 'Use this',
			'talk.helpAnotherWay' => 'Another way',
			'talk.helpFailed' => 'Could not help with that. Try again.',
			'talk.helpEmptyInput' => 'Write something first.',
			'talk.audioUnavailable' => 'Audio is unavailable.',
			'talk.titleFallback' => 'Conversation',
			'talk.youAvatar' => 'You',
			'talk.typing' => ({required Object name}) => '${name} is typing...',
			'talk.wordSheetTitle' => 'Word',
			'talk.expressionSheetTitle' => 'Expression',
			'talk.grammarSheetTitle' => 'Grammar note',
			'talk.partOfSpeech' => 'Part of speech',
			'talk.pronunciation' => 'Pronunciation',
			'talk.ipa' => 'IPA',
			'talk.syllables' => 'Syllables',
			'talk.vowels' => 'Vowels',
			'talk.consonants' => 'Consonants',
			'talk.phonics' => 'Phonics',
			'talk.playPronunciation' => 'Listen',
			'talk.pausePronunciation' => 'Pause',
			'talk.speak' => 'Speak',
			'talk.listening' => 'Listening...',
			'talk.transcribing' => 'Transcribing...',
			'talk.stopRecording' => 'Stop recording',
			'talk.microphoneDenied' => 'Microphone access is needed.',
			'talk.grammarPattern' => 'Pattern',
			'talk.addToWords' => 'Add to Words',
			'talk.addedToWords' => 'Added to Words',
			'talk.addFailed' => 'Could not add. Try again.',
			'talk.nativeShort' => '中',
			'talk.showNative' => 'Show Chinese',
			'talk.hideNative' => 'Hide Chinese',
			'talk.englishHint' => 'More accurate English',
			'talk.speed' => 'Playback speed',
			'talk.naturalWay' => 'A more natural way',
			'talk.youWrote' => 'You wrote',
			'talk.useThis' => 'Use this',
			'talk.copy' => 'Copy',
			'talk.copied' => 'Copied',
			'talk.sentenceDetails' => 'Sentence details',
			'talk.sentenceLoadFailed' => 'Could not load this sentence.',
			'talk.translation' => 'Translation',
			'talk.explanation' => 'Explanation',
			'talk.grammarNotes' => 'Structure',
			'talk.chunks' => 'Chunks',
			'talk.keyWords' => 'Key words',
			'talk.copyEnglish' => 'Copy English',
			'talk.memoryLabel' => 'Use my Soul',
			'talk.memoryHint' => 'Turn off to talk without your saved background.',
			'talk.playNaturalWay' => 'Listen to the natural way',
			'talk.playEnglish' => 'Listen in English',
			'timeline.today' => 'Today',
			'timeline.yesterday' => 'Yesterday',
			'timeline.emptyTitle' => 'What did you see today?',
			'timeline.emptyCopy' => 'Name one thing below. It becomes the first card in your timeline.',
			'timeline.emptyHint' => 'A word or a short sentence is enough.',
			'timeline.composerHint' => 'What did you see?',
			'timeline.send' => 'Send',
			'timeline.nameFailed' => 'Could not name that. Try again.',
			'timeline.commonUsage' => 'Common usage',
			'timeline.example' => 'Example',
			'timeline.loadFailed' => 'Could not load your timeline.',
			'timeline.talkFailed' => 'Could not start the conversation. Try again.',
			'timeline.chunks' => 'Natural chunks',
			'timeline.talkAboutIt' => 'Talk about it',
			'timeline.sceneExtensions' => 'In this scene',
			'timeline.usUk' => 'US / UK',
			'timeline.grammar' => 'Grammar',
			'timeline.moreDetails' => 'More details',
			'timeline.wordDetails' => 'Word details',
			'timeline.showTranslation' => 'See translation',
			'timeline.hideTranslation' => 'Hide translation',
			'timeline.translating' => 'Translating…',
			'timeline.translationFailed' => 'Could not load the translation.',
			'timeline.playMoment' => 'Play sentence',
			'timeline.pauseMoment' => 'Pause sentence',
			'timeline.play' => 'Play word',
			'timeline.pause' => 'Pause word',
			'timeline.speed' => 'Playback speed',
			'timeline.audioUnavailable' => 'Audio is unavailable.',
			'timeline.commandHint' => 'Try “review words” or “start a challenge”.',
			'timeline.composerHintStartChallenge' => 'Try “start a challenge”',
			'timeline.composerHintViewChallenges' => 'Try “show my challenge”',
			'timeline.composerHintWords' => 'Try “my words”',
			'timeline.progressTitle' => 'Trail',
			'timeline.progressWords' => 'Words',
			'timeline.progressConversations' => 'Talks',
			'timeline.progressReads' => 'Reads',
			'timeline.progressPractices' => 'Practices',
			'timeline.speak' => 'Speak',
			'timeline.stopRecording' => 'Stop recording',
			'timeline.listening' => 'Listening…',
			'timeline.transcribing' => 'Transcribing…',
			'timeline.micDenied' => 'Microphone access is off. Turn it on in system settings.',
			'timeline.naming' => 'Naming…',
			'practice.title' => 'Practice',
			'practice.understandTitle' => 'Understand',
			'practice.pronounceTitle' => 'Pronounce',
			'practice.recogniseTitle' => 'Recognise',
			'practice.recallTitle' => 'Recall',
			'practice.useTitle' => 'Use in conversation',
			'practice.next' => 'Next',
			'practice.finish' => 'Finish',
			'practice.done' => 'Done',
			'practice.swipeHint' => 'Swipe to move between steps',
			'practice.swipeBlockedHint' => 'Finish the current task or exercise to continue.',
			'practice.loadFailed' => 'Practice could not load.',
			'practice.emptyTitle' => 'No words to practice',
			'practice.emptyCopy' => 'Save a word first, then come back.',
			'practice.understandHint' => 'Read the meaning and the example.',
			'practice.pronounceHint' => 'Listen, then say it back.',
			'practice.record' => 'Record',
			'practice.stop' => 'Stop',
			'practice.playback' => 'Play back',
			'practice.micDenied' => 'Microphone access is off. You can still listen.',
			'practice.recordingSeconds' => 'Recording {seconds}s',
			'practice.recordingLimit' => 'Up to 10s',
			'practice.contextLabel' => 'Your context',
			'practice.recognisePrompt' => 'Which word did you hear?',
			'practice.recogniseSentencePrompt' => 'Which word fits?',
			'practice.recogniseCorrect' => 'Correct.',
			'practice.recogniseWrong' => 'The answer is “{word}”.',
			'practice.recallPrompt' => 'Type or say the word.',
			'practice.recallHint' => 'Hints',
			'practice.needHint' => 'Need a hint?',
			'practice.recallCorrect' => 'Correct.',
			'practice.recallWrong' => 'Not quite — the word is “{word}”.',
			'practice.hintFirstLetter' => 'First letter',
			'practice.hintIpa' => 'IPA',
			'practice.hintAudio' => 'Audio',
			'practice.hintAnswer' => 'Answer',
			'practice.usePrompt' => 'Say something true about your life with this word.',
			'practice.useOpening' => 'Say something true about your life with “{word}”.',
			'practice.usePlaceholder' => 'Type your sentence',
			'practice.useDonePlaceholder' => 'Conversation complete',
			'practice.send' => 'Send',
			'practice.sending' => 'Sending...',
			'practice.useTurnsLeft' => '{count} more turns',
			'practice.useTurnsDone' => 'Two replies done. Tap Finish when you\'re ready.',
			'practice.useError' => 'Could not send. Try again.',
			'practice.translationLabel' => 'Translation',
			'practice.recastLabel' => 'More natural',
			'practice.completeTitle' => 'Practice complete',
			'practice.completeCount' => 'You have practiced this word {count} times.',
			'practice.hintsUsed' => 'Hints used: {count}',
			'practice.repliesCount' => 'Replies: {count}',
			'practice.practiceAnother' => 'Practice another',
			'practice.leaveTitle' => 'Leave practice?',
			'practice.leaveBody' => 'This session will not be saved.',
			'practice.leaveConfirm' => 'Leave',
			'practice.leaveCancel' => 'Keep practicing',
			'practice.retry' => 'Try again',
			'talks.title' => 'Talks',
			'talks.empty' => 'No talks yet.',
			'talks.emptyHint' => 'Open a word and tap “Talk about it”.',
			'talks.loadFailed' => 'Could not load your talks.',
			'reads.title' => 'Reads',
			'reads.empty' => 'No readings yet.',
			'reads.emptyHint' => 'Your daily reading will appear here.',
			'reads.loadFailed' => 'Could not load your readings.',
			'words.title' => 'Words',
			'words.notebookEyebrow' => 'Vocabulary notebook',
			'words.attempted' => 'Tried',
			'words.yourWords' => 'Your words',
			'words.totalWords' => ({required Object count}) => '${count} words',
			'words.newThisWeek' => ({required Object count}) => '+${count} this week',
			'words.usedInTalkThisWeek' => ({required Object count}) => '${count} used in Talk',
			'words.needsReview' => 'Needs a revisit',
			'words.known' => 'Known',
			'words.showKnown' => 'Show known',
			'words.hideKnown' => 'Hide known',
			'words.knowThis' => 'I know this',
			'words.stillLearning' => 'Still learning',
			'words.seenTimes' => ({required Object count}) => 'seen ${count}×',
			'words.loadFailed' => 'Could not load your words.',
			'words.empty' => 'Named words will appear here.',
			'words.addToWords' => 'Add to words',
			'words.addedToWords' => 'In your words',
			'words.addFailed' => 'Could not add this word. Try again.',
			'words.lookingUp' => 'Looking up this word...',
			'words.loadingMore' => 'Loading more details…',
			'history.title' => 'History',
			'history.empty' => 'No experiences yet.',
			'history.emptyHint' => ({required Object name}) => '${name} will bring something back here after your talks.',
			'history.loadFailed' => 'Could not load your history.',
			'history.detailFailed' => 'Could not load this experience.',
			'history.life' => 'Life experience',
			'history.learning' => 'Learning experience',
			'history.fromConversation' => 'From conversation',
			'history.openConversation' => 'Open conversation',
			'history.evidence' => 'Evidence',
			'history.expressions' => 'Expressions',
			'history.detailTitle' => 'Experience',
			'history.openFocus' => 'Open source',
			'challenge.title' => 'Challenges',
			'challenge.eyebrow' => 'YOUR RHYTHM',
			'challenge.active' => 'In progress',
			'challenge.ended' => 'Past explorations',
			'challenge.empty' => 'No challenges yet.',
			'challenge.start' => 'Start a challenge',
			'challenge.startShort' => 'Start a challenge',
			'challenge.kContinue' => 'Continue',
			'challenge.end' => 'End this round',
			'challenge.endConfirm' => 'End this round? Your words, moments, and conversations stay available.',
			'challenge.name' => 'Name',
			'challenge.nameHint' => 'e.g. Small discoveries around me',
			'challenge.theme' => 'Intention (optional)',
			'challenge.themeHint' => 'e.g. Use these words at work',
			'challenge.duration' => 'Plan',
			'challenge.twoDays' => '2 days',
			'challenge.oneWeek' => 'One week',
			'challenge.custom' => 'Custom',
			'challenge.days' => 'days',
			'challenge.chooseContent' => 'Choose your discoveries',
			'challenge.selectedCount' => '{count} selected',
			'challenge.searchHint' => 'Search discoveries',
			'challenge.filterAll' => 'All',
			'challenge.filterWords' => 'Words',
			'challenge.filterMoments' => 'Moments',
			'challenge.chooseHint' => '3–7 works well',
			'challenge.noMatches' => 'No matches.',
			'challenge.planPreview' => '{count} items · {days} days',
			'challenge.planPreviewHint' => 'Your plan',
			'challenge.noContent' => 'Discover a word or moment first.',
			'challenge.addManual' => 'Add your own',
			'challenge.addManualHint' => 'Type a word or a short sentence',
			'challenge.addManualAction' => 'Add',
			'challenge.addFailed' => 'Could not add that. Try again.',
			'challenge.create' => 'Start this challenge',
			'challenge.createFailed' => 'Could not start the challenge.',
			'challenge.activeExists' => 'Finish your current challenge first.',
			'challenge.progress' => 'Practiced',
			'challenge.visitedOf' => '{visited} / {total} practiced',
			'challenge.markPracticed' => 'Mark as practiced',
			'challenge.due' => 'Your plan is due. Continue or end when you are ready.',
			'challenge.daysLeft' => '{count} days left',
			'challenge.dayLeft' => '{count} day left',
			'challenge.dueToday' => 'Due today',
			'challenge.practiceStart' => 'Start practice',
			'challenge.practiceToday' => 'Practice today',
			'challenge.journey' => 'Day {day} of {total}',
			'challenge.toPractice' => '{count} to practice today',
			'challenge.todayDone' => 'Today done',
			'challenge.allPracticed' => 'All practiced',
			'challenge.today' => 'Today',
			'challenge.otherPlans' => 'Other plans',
			'challenge.finishRound' => 'Finish round',
			'challenge.roundRecap' => 'You practiced {visited} of {total} in this round.',
			'challenge.seeAll' => 'See all',
			'challenge.plansCount' => '{count} plans',
			'challenge.details' => 'Details',
			'challenge.practiceTitle' => 'Practice',
			'challenge.practiceListenSay' => 'Listen & say it',
			'challenge.practiceSayOk' => 'Sounds right',
			'challenge.practiceSayRetry' => 'Try saying it again',
			'challenge.practiceListen' => 'Listen',
			'challenge.practiceSpeak' => 'Say it',
			'challenge.practiceExercise' => 'Practice',
			'challenge.practiceNext' => 'Next',
			'challenge.practiceRecord' => 'Record',
			_ => null,
		} ?? switch (path) {
			'challenge.practiceStop' => 'Stop',
			'challenge.practicePlayback' => 'Play back',
			'challenge.practiceSkip' => 'Skip',
			'challenge.practiceCheck' => 'Check',
			'challenge.practiceCorrect' => 'Correct',
			'challenge.practiceIncorrect' => 'Not quite',
			'challenge.practiceAnswer' => 'Answer: {answer}',
			'challenge.practiceRecap' => 'You practiced {count} today',
			'challenge.practiceDone' => 'Done',
			'challenge.practicePlaceholder' => 'Type your answer',
			'challenge.practiceListenHint' => 'Listen, then say it.',
			'challenge.practiceSpeakHint' => 'Say it out loud, then play it back.',
			'challenge.practiceExerciseHint' => 'Finish this to mark it practiced.',
			'challenge.practiceMicDenied' => 'Microphone unavailable; you can skip.',
			'challenge.practiceSentenceHint' => 'Listen, then say the whole sentence.',
			'challenge.practiceDictation' => 'Listen and type the sentence.',
			'challenge.practiceCloze' => 'Fill in the blank.',
			'challenge.practiceTranslate' => 'Translate into English.',
			'challenge.practiceFreePrompt' => 'Write your own sentence using “{word}”.',
			'challenge.practiceModel' => 'Sample: {answer}',
			'challenge.content' => 'This round',
			'challenge.open' => 'Open',
			'challenge.word' => 'Word',
			'challenge.moment' => 'Moment',
			'challenge.loadFailed' => 'Could not load challenges.',
			'challenge.detailFailed' => 'Could not load this challenge.',
			'challenge.complete' => 'Done',
			'challenge.challengeStart' => 'Start a challenge',
			'challenge.challengeContinue' => 'Continue your challenge',
			'daily.title' => 'Daily listen/read',
			'daily.body' => 'A short reading made from your words.',
			'daily.today' => 'Today\'s reading',
			'daily.listen' => 'Listen',
			'daily.pause' => 'Pause',
			'daily.audioUnavailable' => 'Audio unavailable',
			'daily.question' => 'Think about it',
			'daily.targetWords' => 'Words in this reading',
			'daily.back10' => 'Back 10 seconds',
			'daily.forward10' => 'Forward 10 seconds',
			'daily.translate' => 'Show translation',
			'daily.hideTranslation' => 'Hide translation',
			'daily.translationUnavailable' => 'Translation unavailable',
			'daily.taskToday' => 'Today\'s story',
			'daily.taskPast' => 'Daily story',
			'daily.taskUnread' => '2–3 min · Made with your words',
			'daily.taskDone' => 'Read today · {streak}-day streak',
			'daily.read' => 'Read',
			'daily.readAgain' => 'Read again',
			'daily.finish' => 'I finished',
			'daily.completeTitle' => 'Today\'s reading complete',
			'daily.completeStats' => '{minutes} min · {words} words · {targets} target words',
			'daily.streakDays' => '{count}-day streak',
			'daily.newStoryTomorrow' => 'A new story tomorrow.',
			'daily.madeWith' => 'MADE WITH YOUR WORDS',
			'daily.madeWithBody' => 'A short story built from words you saved recently.',
			'daily.completeUnavailable' => 'Could not save your reading.',
			'daily.completeTitlePast' => 'Reading complete',
			'daily.reminderTitle' => 'Your daily story is ready',
			'daily.reminderBody' => 'A short reading made from your words. 2–3 min.',
			'daily.darkReading' => 'Dark reading',
			'daily.lightReading' => 'Light reading',
			'daily.completeSummary' => '{minutes} min · {words} words',
			'daily.speed' => 'Playback speed',
			'daily.preparing' => 'Preparing today\'s story…',
			'daily.preparingBody' => 'Writing and recording your reading.',
			'daily.usefulEnglish' => 'Useful English',
			'daily.glossaryHint' => 'Tap a word to see its meaning.',
			'ask.title' => 'Ask',
			'ask.entryTooltip' => 'Ask a question',
			'ask.placeholder' => 'Ask anything...',
			'ask.emptyTitle' => 'What are you curious about?',
			'ask.emptyBody' => 'Ask about a word, a sentence, or anything you want to understand.',
			'ask.thinking' => 'Thinking...',
			'ask.error' => 'Could not answer that. Try again.',
			'ask.loadFailed' => 'Could not load this question.',
			'ask.retry' => 'Try again',
			'ask.named' => 'Named',
			'ask.companionGreeting' => ({required Object name}) => 'I\'m ${name}. Let\'s look at English together — a word, a sentence, or why something sounds the way it does.',
			'ask.native' => 'In your language',
			'ask.send' => 'Send question',
			'ask.recent' => 'Recent questions',
			'ask.thread' => 'Question thread',
			'ask.context' => 'From this context',
			'ask.followUpHint' => 'Ask a follow-up...',
			'ask.followUp' => 'Ask follow-up',
			'ask.delete' => 'Delete thread',
			'ask.deleteConfirm' => 'Delete this question thread?',
			'ask.cancel' => 'Cancel',
			'ask.deleteAction' => 'Delete',
			'ask.suggestions' => 'Try asking',
			'ask.suggestion1' => 'What does this mean here?',
			'ask.suggestion2' => 'Why is this grammar used?',
			'ask.suggestion3' => 'Make this sentence more natural.',
			'ask.emptyHistory' => 'Your questions will appear here.',
			'ask.confidenceHigh' => 'Confident',
			'ask.confidenceMedium' => 'Fairly confident',
			'ask.confidenceLow' => 'Not fully sure',
			'ask.helpful' => 'Helpful',
			'ask.notHelpful' => 'Not helpful',
			'ask.feedbackError' => 'Could not save feedback.',
			'ask.agentGreeting' => 'Ask me anything about English — a word, a sentence, or why something sounds the way it does.',
			_ => null,
		};
	}
}
